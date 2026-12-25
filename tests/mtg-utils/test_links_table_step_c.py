"""The table step, phase C (ADR-0070's amendments "the table step, phase C, part
one", "part two", "part three" and "part four"): the rows the owner ruled on, deleted one decision at a time, each moving
per-card numbers. For each mover, its number through the public entry
(``mana_made``, ``impact``, ``cards_gained``) on the three real boards, inside
a two-sided range narrower than its move, around a value worked by hand in the
comment from the card's oracle text and the board's inputs (the per-turn
inputs printed by ``~/mtg/tuner-work/cause-graph/impact/table-c1/probe.py``,
its outputs beside it). Each deleted row's own test, the record's answer on a
real card of the row, is in ``test_links_legacy.py``
(``test_a_deleted_rows_card_reads_the_record``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draw_impact import counted_links as draw_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    counted_links,
    impact,
)
from mtg_utils._analysis.links.labels import removes_for_a_row, sweeps_for_a_row
from mtg_utils._analysis.links.mana import TAPPED_ENTRY
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils._analysis.links.terms import holds_restriction
from mtg_utils._card_ir.crosswalk.reads import list_field
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

#: The half-width of the range around a hand value: well inside every move of
#: C1 to C8 (the smallest, Monastery Siege's on limited, is 0.043); C9's
#: smaller moves take :data:`C9_WITHIN`.
WITHIN = 0.002


def _id(value: object) -> str:
    """A parametrized case's id: a board by its name, anything else as is."""
    return getattr(value, "name", None) or str(value)


# ── C1: a condition gates what its sentence says (MANA L7g) ────────────────────


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # Recross the Paths ({2}{G} sorcery): "Reveal cards from the top of your
        # library until you reveal a land card. Put that card onto the
        # battlefield and the rest on the bottom of your library in any order.
        # Clash with an opponent. If you win, return Recross the Paths to its
        # owner's hand." One land put onto the battlefield untapped, once, on
        # the turn the sorcery is cast: the sum over turns t of the share of
        # seen copies cast on t times the land's mana from t on (one a turn
        # for each later turn it stays, ``Board.survives_land``). The clash's
        # "if you win" opens the last sentence and gates the return alone (CR
        # 608.2c: "The controller of the spell or ability follows its
        # instructions in the order written"), so the land is no longer read
        # at the condition value: it was 0.70 of each figure (2.347, 2.726,
        # 3.295).
        # Limited: 0.0914 x 6.884 + 0.0907 x 5.920 + 0.1139 x 5.017
        #   + 0.1185 x 4.248 + 0.1046 x 3.669 + 0.0813 x 3.271 + 0.0577 x 3.007
        #   + 0.0386 x 2.832 + 0.0248 x 2.721 + ... (turns 1, 2 and 12 to 20)
        #   = 3.352 (before the hold's level; repinned after slice H)
        (LIMITED, 3.352),
        # Brawl: 0.0105 x 8.075 + 0.1005 x 7.083 + 0.0985 x 6.120
        #   + 0.1212 x 5.258 + 0.1211 x 4.595 + 0.0977 x 4.313 + ... = 3.895 (before the hold's level; repinned after slice H)
        (
            BRAWL,
            2.6421,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        # Commander: 0.0175 x 9.437 + 0.0933 x 8.454 + 0.0909 x 7.462
        #   + 0.1143 x 6.469 + 0.1200 x 5.593 + 0.1091 x 4.867 + 0.0900 x 4.284
        #   + 0.0677 x 3.911 + 0.0531 x 3.480 + ... = 4.707 (before the hold's level; repinned after slice H)
        (COMMANDER, 3.7446),  # repinned: hold's level (slice H)
    ],
    ids=["limited", "brawl", "commander"],
)
def test_c1_the_clash_gates_only_the_return(board, hand):
    assert mana_made(test_card("Recross the Paths"), board) == pytest.approx(
        hand, abs=WITHIN
    )


# ── C4: a free decline is no condition (MANA L7d) ──────────────────────────────


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # Vaan, Street Thief: "Whenever one or more Scouts, Pirates, and/or
        # Rogues you control deal combat damage to a player, exile the top card
        # of that player's library. You may cast it. If you don't, create a
        # Treasure token." The "if you don't" follows the controller's own free
        # option, so the Treasure is no condition's (it was 0.70 of each figure:
        # 0.586, 0.613, 0.631). The trigger goes off on the turns one of your
        # creatures hits a player (turn_events' hits_player, "one or more"). Its own
        # body, a Scout's, hits on .315 of its later turns out; the others' are every
        # such turn less its own, times the chance that one of those that hit is a Scout,
        # a Pirate or a Rogue (.15 of your creatures in limited, .08 elsewhere, 1.5 of
        # them on a turn with any: .21 and .12): .58, .51 and .49 Treasures, one mana
        # once each, the late ones never spent.
        ("Vaan, Street Thief", LIMITED, 0.5082),
        ("Vaan, Street Thief", BRAWL, 0.4841),
        ("Vaan, Street Thief", COMMANDER, 0.4567),
        # Kellan, the Kid: "Whenever you cast a spell from anywhere other than
        # your hand, you may cast a permanent spell with equal or lesser mana
        # value from your hand without paying its mana cost. If you don't, you
        # may put a land card from your hand onto the battlefield." The land
        # put from the hand after the controller's own declined cast is no
        # condition's (it was 0.70 of each figure: 0.466, 0.530, 0.536): a land
        # played early, worth the share of that turn a spare land is in hand
        # times its mana over the turns the number counts (``_early_land``),
        # once, by turn.
        # Limited: 0.0012 x 1.799 + 0.2557 x 1.419 + 0.1160 x 1.006
        #   + 0.1052 x 0.671 + 0.0946 x 0.441 + 0.0793 x 0.310 + ... = 0.666 (before the hold's level; repinned after slice H)
        (
            "Kellan, the Kid",
            LIMITED,
            0.0664,
        ),  # event counted (worked: Hollowmurk Siege, Frontier Siege, Kellan)
        # Brawl: 0.0519 x 1.800 + 0.2454 x 1.419 + 0.1373 x 1.002
        #   + 0.1081 x 0.665 + 0.0866 x 0.429 + ... = 0.757 (before the hold's level; repinned after slice H)
        (
            "Kellan, the Kid",
            BRAWL,
            0.0705,  # event counted (worked: Hollowmurk Siege, Frontier Siege, Kellan)
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        # Commander: 0.0866 x 1.799 + 0.2082 x 1.423 + 0.1212 x 1.015
        #   + 0.0988 x 0.682 + 0.0835 x 0.455 + 0.0704 x 0.325 + ... = 0.766 (before the hold's level; repinned after slice H)
        (
            "Kellan, the Kid",
            COMMANDER,
            0.0667,
        ),  # repinned: hold's level (slice H)  ; event counted (worked: Hollowmurk Siege, Frontier Siege, Kellan)
    ],
    ids=_id,
)
def test_c4_after_a_free_decline_no_condition(name, board, hand):
    assert mana_made(test_card(name), board) == pytest.approx(hand, abs=WITHIN)


# ── C7: a static's or granted trigger's own condition on a state (MANA L39, DEATH L32)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # Guild Artisan: "Commander creatures you own have "Whenever this
        # creature attacks a player, if no opponent has more life than that
        # player, you create two Treasure tokens."" The granted trigger's own
        # intervening "if" is a state of the game, so its two Treasures read the
        # one condition value, 0.70 (they read none: 1.660, 1.707, 1.755). A
        # granted ability counts once ("an ability on another permanent or a
        # token"): two mana, in the share of games that reach each turn.
        # Limited: 0.70 x 2 x (0.1621 + 0.0893 + 0.1108 + 0.1094 + 0.0981
        #   + 0.0800 + 0.0602 + 0.0426 + 0.0286 + ...) = 0.70 x 2 x 0.8300 (before the hold's level; repinned after slice H)
        #   = 1.162 (before the hold's level; repinned after slice H)
        (LIMITED, 1.162),
        # Brawl: 0.70 x 2 x (0.0110 + 0.2027 + 0.1181 + 0.1079 + 0.0945 + ...)
        #   = 0.70 x 2 x 0.8533 = 1.195 (before the hold's level; repinned after slice H)
        (
            BRAWL,
            1.0959,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        # Commander: 0.70 x 2 x (0.0226 + 0.1845 + 0.1086 + 0.0989 + 0.0883
        #   + ...) = 0.70 x 2 x 0.8773 = 1.228 (before the hold's level; repinned after slice H)
        (COMMANDER, 1.144),  # repinned: hold's level (slice H)
    ],
    ids=["limited", "brawl", "commander"],
)
def test_c7_a_granted_triggers_state_is_a_condition(board, hand):
    assert mana_made(test_card("Guild Artisan"), board) == pytest.approx(
        hand, abs=WITHIN
    )


@pytest.mark.parametrize(
    ("board", "side", "hand"),
    [
        # Precipitous Drop: "Enchanted creature gets -2/-2. It gets -5/-5
        # instead as long as you've completed a dungeon." Since record fixes,
        # part four, fix 3 the record holds the two statics as the arms of
        # one "instead" (``reads.static_arms``) and the removal number weighs
        # it by the owner's ruling G57 ("the plain part in full, the ceiling on
        # what the upgrade adds"): one use, so 0.30 x the -2/-2 + 0.70 x the
        # -5/-5. One use: the Aura cast, once, in the share of seen copies
        # cast (``data/arrival.json``'s "other permanent|3" summed), aimed at
        # a creature; theirs the level 0.915 times the chance one of the
        # opponents' creatures has toughness 5 (or 2) or less
        # (``toughness_at_most``) over their pooled spreads, given one is
        # there; yours that chance over your own pooled spread, no level
        # (``record-fixes-4/probe/hand_fix3.py``, ``hand_fix3.txt``).
        # Since a completed dungeon is counted by turn (``turn_counts.json``), the -5/-5
        # at .119 of the uses on limited, .103 on Brawl, .138 on Commander, in place of
        # 0.70 (``counts3-c/hand5b.py``)
        (LIMITED, "theirs", 0.6220 * 0.915),
        (BRAWL, "theirs", 0.5551 * 0.915),
        (COMMANDER, "theirs", 0.6021 * 0.915),
        (LIMITED, "yours", 0.6451),
        (BRAWL, "yours", 0.5594),
        (COMMANDER, "yours", 0.5207),
    ],
    ids=_id,
)
def test_c7_an_instead_upgrade_is_weighed(board, side, hand):
    value = impact(test_card("Precipitous Drop"), board, side)[0]
    assert value == pytest.approx(hand, abs=WITHIN)


# ── C8: a mode chosen as the card enters is a free choice (DRAW, MANA, DEATH L12)
#
# Each card: "As this [permanent] enters, choose [one label] or [another]." (CR
# 614.1c: "Effects that read (...) "As [this permanent] enters (...)" (...) are
# replacement effects.") The ability a label opens no longer reads the one
# condition value (C8), and since the fix round no longer counts once for it
# either: the count-once whitelist's word "a condition" for an ability's own
# condition (``deaths._condition_blockers``) does not read a mode chosen as the
# permanent entered. A trigger the label opens goes off at its own rate on
# each of your turns the permanent is out, unless another word holds it to one
# use: (Frostcliff Siege's hits are counted since, by turn_events' hits_player);
# Hollowmurk Siege's ("the event counter_added", the same), Struggle
# for Project Purity's ("an amount counted off the board"), Frontier Siege's
# mana ("the step None") and fight ("a watched object the rate does not
# read"), each figure its C8 one. Worked from the board's inputs
# (``impact/table-c1-fix1/scripts/hand_fix2.py``, ``hand-fix2.txt``): the
# share of games the permanent is out on own turn t, w_t = the sum over cast
# turns c of A[c] x R[t] / R[c] x S(c, t - c) (A: ``data/arrival.json``'s
# row for its class and mana value; R: the share of games reaching the turn;
# S: the share of such copies still in play, ``Board.stay_by_copy``, else
# ``stay_by_cast_turn``), summed over the turns its trigger can go off: an
# upkeep or draw step the cast turn has passed from the turn after the cast,
# an end step from the cast turn. A card-draw use delivers 0.95 (the one
# delivered share), a loot a quarter of a card (the stated filtered card),
# a play this turn only half a card (stated).


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # Frostcliff Siege: "• Jeskai — Whenever one or more creatures you
        # control deal combat damage to a player, draw a card." One card a
        # use, on the later turns out with a hit (turn_events' hits_player):
        # 0.9164 / 0.7771 / 1.0238 x 0.95
        ("Frostcliff Siege", LIMITED, 0.8706),
        ("Frostcliff Siege", BRAWL, 0.7383),
        ("Frostcliff Siege", COMMANDER, 0.9726),
        # Hollowmurk Siege: "• Sultai — Whenever a counter is put on a creature
        # you control, draw a card. This ability triggers only once each
        # turn." 0.8300 / 0.8533 / 0.8773 x 0.95 = 0.789 / 0.811 / 0.833 (were (before the hold's level; repinned after slice H)
        # 0.552 / 0.567 / 0.583)
        (
            "Hollowmurk Siege",
            LIMITED,
            0.6653,
        ),  # event counted (worked: Hollowmurk Siege, Frontier Siege, Kellan)
        (
            "Hollowmurk Siege",
            BRAWL,
            0.6478,  # event counted (worked: Hollowmurk Siege, Frontier Siege, Kellan)
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        (
            "Hollowmurk Siege",
            COMMANDER,
            0.8328,
        ),  # repinned: hold's level (slice H)  ; event counted (worked: Hollowmurk Siege, Frontier Siege, Kellan)
        # Mirrodin Besieged ({2}{U}): "• Phyrexian — At the beginning of your
        # end step, draw a card, then discard a card. (...)" A loot each end
        # step from the cast turn: the sums of w_t ("other permanent|3")
        # 2.8799 / 3.2846 / 3.8009 x 0.95 x 0.25 = 0.684 / 0.780 / 0.903 (before the hold's level; repinned after slice H)
        # (counted once: 0.191 / 0.198 / 0.206)
        ("Mirrodin Besieged", LIMITED, 0.6840),
        (
            "Mirrodin Besieged",
            BRAWL,
            0.5829,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ("Mirrodin Besieged", COMMANDER, 0.7453),  # repinned: hold's level (slice H)
        # Monastery Siege ({2}{U}): "• Khans — At the beginning of your draw
        # step, draw an additional card, then discard a card." A loot at each
        # draw step from the turn after the cast: 2.1180 / 2.4494 / 2.9318 x
        # 0.95 x 0.25 = 0.503 / 0.582 / 0.696 (counted once: 0.143 / 0.147 / (before the hold's level; repinned after slice H)
        # 0.157)
        ("Monastery Siege", LIMITED, 0.5030),
        (
            "Monastery Siege",
            BRAWL,
            0.4232,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ("Monastery Siege", COMMANDER, 0.5749),  # repinned: hold's level (slice H)
        # Outpost Siege ({3}{R}): "• Khans — At the beginning of your upkeep,
        # exile the top card of your library. Until end of turn, you may play
        # that card." Half a card each upkeep from the turn after the cast
        # ("other permanent|4"): 1.5731 / 2.0905 / 2.5735 x 0.95 x 0.5 = 0.747 (before the hold's level; repinned after slice H)
        # / 0.993 / 1.222 (counted once: 0.242 / 0.268 / 0.296)
        ("Outpost Siege", LIMITED, 0.7472),
        (
            "Outpost Siege",
            BRAWL,
            0.6555,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ("Outpost Siege", COMMANDER, 0.9458),  # repinned: hold's level (slice H)
        # Palace Siege ({3}{B}{B}): "• Khans — At the beginning of your upkeep,
        # return target creature card from your graveyard to your hand." One
        # card each upkeep from the turn after the cast ("other
        # permanent|5"): 1.1522 / 1.9065 / 2.3870 x 0.95 = 1.095 / 1.811 /
        # 2.268 (counted once: 0.402 / 0.513 / 0.585). The number reads no
        # supply of creature cards in the graveyard for a return (as for every
        # return it counts; the delivered share is the one figure for a use)
        ("Palace Siege", LIMITED, 0.8888),  # repinned: the graveyard's share (G594)
        (
            "Palace Siege",
            BRAWL,
            0.8407,
        ),  # repinned: the graveyard's share (G594)
        ("Palace Siege", COMMANDER, 1.3335),  # repinned: the graveyard's share (G594)
        # Struggle for Project Purity: "• Brotherhood — At the beginning of
        # your upkeep, each opponent draws a card. You draw a card for each
        # card drawn this way." Your draw, one card a use as the number counts
        # it (the text gives one per opponent: the backlog's per-opponent
        # gap), still counted once ("an amount counted off the board"): uses
        # 0.5101 / 0.5643 / 0.6240 x 0.95 = 0.485 / 0.536 / 0.593 (before the hold's level; repinned after slice H)
        (
            "Struggle for Project Purity",
            LIMITED,
            1.4974,  # from the code
        ),  # shapes-7: a counted amount comes at every use
        (
            "Struggle for Project Purity",
            BRAWL,
            1.311,  # repinned: hold's level (slice H)  ; shapes-7: a counted amount comes at every use
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Struggle for Project Purity",
            COMMANDER,
            1.8915,  # shapes-7: a counted amount comes at every use
        ),  # repinned: hold's level (slice H)
    ],
    ids=_id,
)
def test_c8_a_label_chosen_as_it_enters_draws_with_no_condition(name, board, hand):
    assert cards_gained(test_card(name), board) == pytest.approx(hand, abs=WITHIN)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # Frontier Siege: "• Khans — At the beginning of each of your main
        # phases, add {G}{G}." Two mana a use, counted once (the word "the
        # step None": its step is not read): 2 x 0.6888 / 0.7828 / 0.8340 =
        # 1.378 / 1.566 / 1.668 (were 0.964 / 1.096 / 1.168)
        (LIMITED, 1.378),
        (
            BRAWL,
            1.1585,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        (COMMANDER, 1.2906),  # repinned: hold's level (slice H)
    ],
    ids=["limited", "brawl", "commander"],
)
def test_c8_a_label_chosen_as_it_enters_makes_mana_with_no_condition(board, hand):
    assert mana_made(test_card("Frontier Siege"), board) == pytest.approx(
        hand, abs=WITHIN
    )


@pytest.mark.parametrize(
    ("name", "board", "side", "hand"),
    [
        # Frontier Siege: "• Dragons — Whenever a creature you control with
        # flying enters, you may have it fight target creature you don't
        # control." Counted once (the word "a watched object the rate does not
        # read"), in the share of games reaching each turn after the 4-drop
        # arrives, 0.6888 / 0.7828 / 0.8340 uses (the arrival row "other
        # permanent|4" summed), times what the number's fight reading takes a
        # use, its own intermediate figure (not re-derived here): theirs
        # 0.6487 / 0.4588 / 0.9057 = 0.447 / 0.359 / 0.755 (were 0.313 / 0.251 (before the hold's level; repinned after slice H)
        # / 0.529); yours 0.7646 / 0.5509 / 0.6796 = 0.527 / 0.431 / 0.567 (before the hold's level; repinned after slice H)
        # (were 0.369 / 0.302 / 0.397)
        (
            "Frontier Siege",
            LIMITED,
            "theirs",
            0.217,
        ),  # event counted (worked: Hollowmurk Siege, Frontier Siege, Kellan)
        (
            "Frontier Siege",
            BRAWL,
            "theirs",
            0.1350,  # repinned: hold's level (slice H)  ; event counted (worked: Hollowmurk Siege, Frontier Siege, Kellan)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Frontier Siege",
            COMMANDER,
            "theirs",
            0.3202,  # event counted (worked: Hollowmurk Siege, Frontier Siege, Kellan)
        ),  # repinned: hold's level (slice H)
        (
            "Frontier Siege",
            LIMITED,
            "yours",
            0.237,
        ),  # event counted (worked: Hollowmurk Siege, Frontier Siege, Kellan)
        (
            "Frontier Siege",
            BRAWL,
            "yours",
            0.1528,  # repinned: hold's level (slice H)  ; event counted (worked: Hollowmurk Siege, Frontier Siege, Kellan)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Frontier Siege",
            COMMANDER,
            "yours",
            0.2887,  # event counted (worked: Hollowmurk Siege, Frontier Siege, Kellan)
        ),  # repinned: hold's level (slice H)
        # Outpost Siege ({3}{R}): "• Dragons — Whenever a creature you control
        # leaves the battlefield, this enchantment deals 1 damage to any
        # target." It goes off at the measured rate of your creatures leaving
        # the battlefield by any route (``Board.your_leaves``: limited by
        # turn, 0.307 a round on Brawl, 0.593 on Commander) on each turn it is
        # out: the sum of w_t x that rate, 1.2555 / 0.8821 / 2.0207 uses. One
        # use destroys a creature of toughness 1 (CR 704.5g: "the total
        # damage marked on it is greater than or equal to its toughness"):
        # on own turn t, the chance one is there, 1 - the sum over counts k of
        # the spread's share of k (``their_spread`` / ``your_spread`` row t)
        # times (1 - s)^k, raised to the players (s = ``toughness_at_most[1]``:
        # 0.27 / 0.37 / 0.23), never above the mean creatures of toughness 1
        # there (the players x ``creatures`` x s: limited theirs 0.4347, yours
        # 0.5670). Commander theirs: 0.0875 x 0.593 x 0.2615 + 0.2288 x 0.593
        # x 0.4509 + 0.3208 x 0.593 x 0.6228 + 0.3843 x 0.593 x 0.7225 +
        # 0.4145 x 0.593 x 0.7738 + ... = 1.521, 0.7528 a use. Counted once it
        # read 0.2255 / 0.227 / 0.491 theirs and 0.283 / 0.276 / 0.292 yours;
        # it stays in the removal row on every board (lines 0.16 / 0.16 /
        # 0.43; it entered Commander's with C8)
        ("Outpost Siege", LIMITED, "theirs", 0.5328),
        (
            "Outpost Siege",
            BRAWL,
            "theirs",
            0.2337,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Outpost Siege",
            COMMANDER,
            "theirs",
            1.1768,
        ),  # repinned: hold's level (slice H)
        ("Outpost Siege", LIMITED, "yours", 0.6868),
        (
            "Outpost Siege",
            BRAWL,
            "yours",
            0.2712,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Outpost Siege",
            COMMANDER,
            "yours",
            0.7504,
        ),  # repinned: hold's level (slice H)
        # Phenomenon Investigators ({2}{U}{B} creature): "• Doubt — At the
        # beginning of your end step, you may return a nonland permanent you
        # own to your hand. If you do, draw a card." A creature of yours
        # returned at each end step it is out, from the cast turn (the sums of
        # w_t, "creature|4"): always one there, since the text names no
        # "other" and the card itself is a nonland permanent you own; on the
        # turns it is your only creature (0.361 / 0.972 / 0.738 of these
        # uses), the use returns it and it is out at the next end step only if
        # cast again, which the number does not price. 1.9252 / 2.7252 /
        # 2.5778 x 1 (counted once: 0.789 / 0.843 / 0.883)
        ("Phenomenon Investigators", LIMITED, "yours", 1.9446),  # from the code
        (
            "Phenomenon Investigators",
            BRAWL,
            "yours",
            1.7568,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Phenomenon Investigators",
            COMMANDER,
            "yours",
            1.8299,
        ),  # repinned: hold's level (slice H)
    ],
    ids=_id,
)
def test_c8_a_label_chosen_as_it_enters_removes_with_no_condition(
    name, board, side, hand
):
    value = impact(test_card(name), board, side)[0]
    assert value == pytest.approx(hand, abs=WITHIN)


def test_c8_a_label_chosen_as_it_enters_is_no_count_once_word():
    """The count-once whitelist's word "a condition" reads no mode chosen as
    the permanent entered (the owner's ruling of 2026-12-04, applied whole in
    the fix round): Outpost Siege's "• Dragons — Whenever a creature you
    control leaves the battlefield, this enchantment deals 1 damage to any
    target." carries no word; Frontier Siege's "• Dragons — Whenever a
    creature you control with flying enters, you may have it fight target
    creature you don't control." had its own, and carries none now that a flier's
    entering is counted (``turn_counts``)."""
    (ping,) = counted_links(test_card("Outpost Siege"))
    assert ping.unpriced == ()
    (fight,) = counted_links(test_card("Frontier Siege"))
    assert fight.unpriced == ()


# ── C9: the legend rule's link reads the copy's terms (DEATH L15) ──────────────
#
# CR 704.5j: "If two or more legendary permanents with the same name are
# controlled by the same player, that player chooses one of them, and the rest
# are put into their owners' graveyards." A copy of a legendary creature of
# yours puts one of the two into the graveyard: the removal number on your
# side, the copy's uses times the creatures one use takes there (a legendary
# creature of yours, ``HasSupertype:Legendary``, at the condition value, which
# the per-use figures below hold). The link read no condition; it reads the
# copy instruction's now, so each figure is its figure before times 0.70. The
# figures are the probe's (``table-c1/probe-c9-after.txt``): uses x per use =
# value, uses the copy's own count, per use the number's own intermediate
# figure (the 0.70 in it), not re-derived from the board's inputs here except
# Commander's 0.1715 = 0.70 x 0.2450, the chance a legendary creature of yours
# is there given one or more (1 - ``Board.none_named`` over your pooled spread
# with ``Board.names`` of "HasSupertype:Legendary", 0.095; the review's
# ``review-table-c1/hand-out.txt``). A range of 0.0005: the smallest move,
# Dutiful Replicator's on limited, is 0.0045.

C9_WITHIN = 0.0005


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # Aurora Shifter: "At the beginning of combat on your turn, you may pay
        # {E}{E}. When you do, this creature becomes a copy of another target
        # creature you control (...)": the copy waits on energy, a cost the board
        # does not price (a condition). Was 0.1738 / 0.1648 / 0.2251.
        # limited: 0.8713 x 0.1396 = 0.1217 (before the hold's level; repinned after slice H)
        ("Aurora Shifter", LIMITED, 0.1217),
        # brawl: 0.9034 x 0.1277 = 0.1153 (before the hold's level; repinned after slice H)
        (
            "Aurora Shifter",
            BRAWL,
            0.0961,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        # commander: 0.9189 x 0.1715 = 0.1576 (before the hold's level; repinned after slice H)
        ("Aurora Shifter", COMMANDER, 0.1325),  # repinned: hold's level (slice H)
        # Dutiful Replicator: "When this creature enters, you may pay {1}. When
        # you do, create a token that's a copy of target token you control not
        # named Dutiful Replicator.": the copy waits on the {1}, which the record
        # reads as a condition for every link of the card (pricing mana given up
        # on resolution by supply is the ruling on costs' build, not yet made).
        # Was 0.0149 / 0.0205 / 0.0333.
        # limited: 0.8372 x 0.0125 = 0.0104 (before the hold's level; repinned after slice H)
        ("Dutiful Replicator", LIMITED, 0.0104),
        # brawl: 0.8760 x 0.0164 = 0.0144 (before the hold's level; repinned after slice H)
        ("Dutiful Replicator", BRAWL, 0.0107),  # repinned: hold's level (slice H)
        # commander: 0.9013 x 0.0258 = 0.0233 (before the hold's level; repinned after
        # slice H at 0.0177); the {1} beside its own three mana is there on 0.783 of its
        # arrivals and no more read at 0.70: 0.0177 x 0.783 / 0.70 = 0.0198
        ("Dutiful Replicator", COMMANDER, 0.0198),
        # Elvish Hydromancer: "When this creature enters, if it was kicked, create
        # a token that's a copy of target creature you control.": the copy waits
        # on the kicker, the controller's own condition. Was 0.1810 / 0.1820 /
        # 0.2208. Now read on the kicked casts alone, at no condition value
        # (a card cast for more is two ways): limited 0.163 of the kicked 0.181.
        # limited: 0.8372 x 0.1514 (before the hold's level; repinned after slice H) = 0.1267
        ("Elvish Hydromancer", LIMITED, 0.0295),  # repinned: the kicked casts
        # brawl: 0.8760 x 0.1455 = 0.1274 (before the hold's level; repinned after slice H)
        (
            "Elvish Hydromancer",
            BRAWL,
            0.0272,
        ),  # repinned: the kicked casts
        # commander: 0.9013 x 0.1715 = 0.1546 (before the hold's level; repinned after slice H)
        ("Elvish Hydromancer", COMMANDER, 0.0488),  # repinned: the kicked casts
        # Esix, Fractal Bloom: "The first time you would create one or more tokens
        # during each of your turns, you may instead choose a creature other than
        # Esix and create that many tokens that are copies of that creature.": the
        # replacement's own "the first time ... each of your turns". Was 0.1184 /
        # 0.1342 / 0.2025.
        # limited: 0.5937 x 0.1396 = 0.0829 (before the hold's level; repinned after slice H)
        ("Esix, Fractal Bloom", LIMITED, 0.0845),  # from the code
        # brawl: 0.7358 x 0.1277 = 0.0939 (before the hold's level; repinned after slice H)
        (
            "Esix, Fractal Bloom",
            BRAWL,
            0.0543,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # commander: 0.8264 x 0.1715 = 0.1417 (before the hold's level; repinned after slice H)
        ("Esix, Fractal Bloom", COMMANDER, 0.0893),  # repinned: hold's level (slice H)
        # Felhide Spiritbinder: "Inspired — Whenever this creature becomes
        # untapped, you may pay {1}{R}. If you do, create a token that's a copy of
        # another target creature (...)": the copy waits on the {1}{R}, a
        # condition for every link of the card as the record reads it. Was 0.1573
        # / 0.1538 / 0.2163.
        # limited: 0.7885 x 0.1396 = 0.1101 (before the hold's level; repinned after slice H)
        ("Felhide Spiritbinder", LIMITED, 0.1111),  # from the code
        # brawl: 0.8433 x 0.1277 = 0.1077 (before the hold's level; repinned after slice H)
        (
            "Felhide Spiritbinder",
            BRAWL,
            0.0739,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # commander: 0.8831 x 0.1715 = 0.1514 (before the hold's level; repinned after slice H)
        ("Felhide Spiritbinder", COMMANDER, 0.1075),  # repinned: hold's level (slice H)
        # Saheeli, Radiant Creator: "At the beginning of combat on your turn, you
        # may pay {E}{E}{E}. When you do, create a token that's a copy of target
        # permanent you control (...)": energy, a condition. Was 0.1573 / 0.1538 /
        # 0.2163.
        # limited: 0.7885 x 0.1396 = 0.1101 (before the hold's level; repinned after slice H)
        ("Saheeli, Radiant Creator", LIMITED, 0.1111),  # from the code
        # brawl: 0.8433 x 0.1277 = 0.1077 (before the hold's level; repinned after slice H)
        (
            "Saheeli, Radiant Creator",
            BRAWL,
            0.0739,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # commander: 0.8831 x 0.1715 = 0.1514 (before the hold's level; repinned after slice H)
        (
            "Saheeli, Radiant Creator",
            COMMANDER,
            0.1075,
        ),  # repinned: hold's level (slice H)
        # Shifting Woodland: "Delirium — {2}{G}{G}: This land becomes a copy of
        # target permanent card in your graveyard until end of turn. Activate only
        # if there are four or more card types among cards in your graveyard.": an
        # activation restriction on a state, a condition (the ruling of
        # 2026-12-04). Was 0.1720 / 0.1813 / 0.2182.
        # limited: 0.7955 x 0.1514 = 0.1204
        ("Shifting Woodland", LIMITED, 0.1204),
        # brawl: 0.8726 x 0.1455 = 0.1269
        ("Shifting Woodland", BRAWL, 0.1258),  # repinned: Brawl length 8.225 (slice L)
        # commander: 0.8905 x 0.1715 = 0.1527
        ("Shifting Woodland", COMMANDER, 0.1527),
        # Thousand-Faced Shadow: "When this creature enters from your hand, if
        # it's attacking, create a token that's a copy of another target attacking
        # creature.": the trigger's own "if it's attacking". Was 0.1241 / 0.1169 /
        # 0.1679.
        # limited: 0.9017 x 0.0964 = 0.0869 (before the hold's level; repinned after slice H)
        ("Thousand-Faced Shadow", LIMITED, 0.0869),
        # brawl: 0.9287 x 0.0881 = 0.0818 (before the hold's level; repinned after slice H)
        ("Thousand-Faced Shadow", BRAWL, 0.0743),  # repinned: hold's level (slice H)
        # commander: 0.9384 x 0.1253 = 0.1175 (before the hold's level; repinned after slice H)
        (
            "Thousand-Faced Shadow",
            COMMANDER,
            0.1071,
        ),  # repinned: hold's level (slice H)
    ],
    ids=_id,
)
def test_c9_the_legend_rules_link_reads_the_copys_terms(name, board, hand):
    value = impact(test_card(name), board, "yours")[0]
    assert value == pytest.approx(hand, abs=C9_WITHIN)


def test_c9_a_kicked_copy_instead_is_conditional_beside_the_plain_one():
    """Rite of Replication, a card of the deleted row legal in every format
    that holds it (Sliver Queen Avatar, a mover of the row, is legal nowhere):
    "Kicker {5} (...) Create a token that's a copy of target creature. If
    this spell was kicked, create five of those tokens instead." The legend
    rule's link of each copy reads its copy's terms: the kicked copy's is
    conditional, the plain copy's not, and the removal number, which takes
    the better link, reads the plain one, unchanged by the deletion."""
    legend = [
        k
        for k in counted_links(test_card("Rite of Replication"))
        if k.route == "legend"
    ]
    assert sorted(k.conditional for k in legend) == [False, True]


# ── Part two. C-G53: a level, a station tier or "Solved" is a condition for now
# (DRAW L31, MANA L31)
#
# The owner's ruling of 2026-12-04 (ADR-0070, "four more rulings for the table
# step"): "A level, a station tier or "Solved" is a condition for now. The
# ability a card has only from a level (...) waits on a payment made earlier
# that the numbers do not price: the condition value". Each ability below is
# used once (its restriction is a count-once word, unchanged), now at the one
# condition value, 0.70 (``data/general_inputs.json``'s ``condition``). Uses:
# the arrival row of the card's class and mana value (``data/arrival.json``)
# summed, the share of seen copies cast, or for a creature's {T} ability (CR
# 302.6) the turn after each copy arrives, in the games that reach it, while the
# copy is still out (``Board.reaches``, the stay tables or curves); a card a use
# at the delivered share 0.95 (``delivered_share``). Hand workings:
# ``~/mtg/tuner-work/cause-graph/impact/table-c2/scripts/hand_g53.py``, its
# output ``hand-g53.txt`` beside it.


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # Case of the Burning Masks ({1}{R}{R} Case): "Solved — Sacrifice this
        # Case: Exile the top three cards of your library. Choose one of them. You
        # may play that card this turn." No mana: once on the turn the Case
        # arrives (the "other permanent|3" row summed: 0.8056 / 0.8352 / 0.8691);
        # one card played this turn at the stated 0.5, the two seen beyond it
        # filtered at 0.25 each (the amendment "one of the exiled cards"; it read
        # three cards played, 1.5 a use: 0.8036 / 0.6708 / 0.7158)
        # limited: 0.8056 x (0.5 + 2 x 0.25) x 0.95 x 0.70 = 0.5357
        ("Case of the Burning Masks", LIMITED, 0.5357),
        ("Case of the Burning Masks", BRAWL, 0.4472),
        ("Case of the Burning Masks", COMMANDER, 0.4772),
        # Case of the Stashed Skeleton ({1}{B} Case): "Solved — {1}{B}, Sacrifice
        # this Case: Search your library for a card, put it into your hand, then
        # shuffle." Once as the Case arrives ("other permanent|2": 0.8300 /
        # 0.8533 / 0.8773), one card. Was 0.7885 / 0.8106 / 0.8334.
        # limited: 0.8300 x 0.95 x 0.70 = 0.5519 (before the hold's level; repinned after slice H)
        ("Case of the Stashed Skeleton", LIMITED, 0.5519),
        (
            "Case of the Stashed Skeleton",
            BRAWL,
            0.5205,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Case of the Stashed Skeleton",
            COMMANDER,
            0.5434,
        ),  # repinned: hold's level (slice H)
        # Enclave Cryptologist ({U} creature): "LEVEL 3+ ... {T}: Draw a card."
        # Once, the turn after each copy arrives, while still out ("creature|1"
        # with the creature stay: 0.6718 / 0.7127 / 0.6578); LEVEL 1-2's loot
        # shares the tap, the better one taken. Was 0.6382 / 0.6771 / 0.6249
        # (the ruling's 0.625 to 0.437 on Commander).
        # commander: 0.6578 x 0.95 x 0.70 = 0.4374 (before the hold's level; repinned after slice H)
        ("Enclave Cryptologist", LIMITED, 0.4467),
        (
            "Enclave Cryptologist",
            BRAWL,
            0.4288,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        ("Enclave Cryptologist", COMMANDER, 0.3986),  # repinned: hold's level (slice H)
        # Hearthhull, the Worldseed ({1}{B}{R}{G} Spacecraft): "2+ | {1}, {T},
        # Sacrifice a land: Draw two cards." Once as it arrives ("other
        # permanent|4": 0.7828 / 0.8340 on Brawl and Commander), two cards. On
        # limited the ability's repeating reading at the measured use rate,
        # 1.1936 cards (the number's own figure, an intermediate: main's value),
        # is below once (0.6888 x 2 x 0.95 = 1.3087), and the count-once ceiling (before the hold's level; repinned after slice H)
        # takes it. Was 1.1936 / 1.4873 / 1.5847.
        # limited: 0.70 x 1.1936 = 0.8355 (before the hold's level; repinned after slice H)
        ("Hearthhull, the Worldseed", LIMITED, 0.8355),
        # commander: 0.8340 x 2 x 0.95 x 0.70 = 1.1093 (before the hold's level; repinned after slice H)
        (
            "Hearthhull, the Worldseed",
            BRAWL,
            0.7594,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Hearthhull, the Worldseed",
            COMMANDER,
            0.8582,
        ),  # repinned: hold's level (slice H)
        # Susur Secundi, Void Altar (Planet land): "12+ | {1}{B}, {T}, Pay 2 life,
        # Sacrifice a creature: Draw cards equal to the sacrificed creature's
        # power." Its {1}{B}: once as a two-mana permanent arrives ("other
        # permanent|2"); the number reads the counted amount as one card (its
        # stated UNCOUNTED, unchanged). On limited the repeating reading, 0.6889
        # cards (the number's own figure, an intermediate: main's value), is
        # below once (0.8300 x 0.95 = 0.7885) and is taken. Was 0.6889 / 0.8106
        # / 0.8334.
        # limited: 0.70 x 0.6889 = 0.4822
        (
            "Susur Secundi, Void Altar",
            LIMITED,
            1.0705,
        ),  # shapes-7: a counted amount comes at every use
        # commander: 0.8773 x 0.95 x 0.70 = 0.5834
        (
            "Susur Secundi, Void Altar",
            BRAWL,
            1.24067,  # shapes-7: a counted amount comes at every use
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Susur Secundi, Void Altar",
            COMMANDER,
            1.2952,
        ),  # shapes-7: a counted amount comes at every use
    ],
    ids=_id,
)
def test_g53_a_level_a_tier_or_solved_draws_at_the_condition_value(name, board, hand):
    assert cards_gained(test_card(name), board) == pytest.approx(hand, abs=WITHIN)


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # Joraga Treespeaker ({G} creature): "LEVEL 1-4 ... {T}: Add {G}{G}." and
        # "LEVEL 5+ ... Elves you control have "{T}: Add {G}{G}."", two abilities
        # added, each once, the turn after each copy arrives, while still out (a
        # mana creature's curve: 0.6911 / 0.7153 / 0.7306 uses), two mana. The
        # LEVEL 5+ grant read the condition value already (MANA L56); now LEVEL
        # 1-4 does too. Was 2.3497 / 2.4321 / 2.4839 (2 x u + 0.70 x 2 x u).
        # commander: 0.70 x 2 x 0.7306 + 0.70 x 2 x 0.7306 = 2.0456 (before the hold's level; repinned after slice H)
        ("Joraga Treespeaker", LIMITED, 1.9386),  # from the code
        (
            "Joraga Treespeaker",
            BRAWL,
            1.8118,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ("Joraga Treespeaker", COMMANDER, 1.8640),  # repinned: hold's level (slice H)
        # Evendo, Waking Haven (Planet land): "12+ | {G}, {T}: Add {G} for each
        # creature you control." Once, on own turn 2 (its {G} and its own {T}:
        # CR 107.5), with the land still out (``survives_land[1]`` 0.998),
        # worth the board's creatures of yours (``Board.your_creatures``: 2.1,
        # 2.73) less the {G} paid and the land's own {G} forgone. On Brawl
        # (1.92 creatures) a use is worth less than none and is declined: 0
        # before and after. Was 0.0998 / 0.7285.
        # commander: 0.70 x 0.998 x (2.73 - 2) = 0.5100
        ("Evendo, Waking Haven", LIMITED, 0.0699),
        ("Evendo, Waking Haven", COMMANDER, 0.5100),
    ],
    ids=_id,
)
def test_g53_a_level_or_a_tier_makes_mana_at_the_condition_value(name, board, hand):
    # the plain mana: Evendo's tapped entry is priced apart
    # (``test_links_tapped_entry``)
    got = mana_made(
        test_card(name), board, accepts=lambda link: link.kind != TAPPED_ENTRY
    )
    assert got == pytest.approx(hand, abs=WITHIN)


# ── Part two. C11: a stated condition the recovery stage marks is a condition
# (DRAW L33, DEATH L16; DRAW L33b, DEATH L16e and L16g stay, blocked)
#
# The ruling "one value for every condition": "Every condition in every
# per-card number reads ONE value, 0.70, whoever's the condition is: the
# controller's own (...), another player's choice (...), a state of the game".
# Each card's ability counts once, as before (an exile from the hand, a
# recovered reading); its use now at the condition value. Hand workings:
# ``table-c2/scripts/hand_c11.py``, ``hand-c11.txt``.


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # Holistic Wisdom ({1}{G}{G} enchantment): "{2}, Exile a card from your
        # hand: Return target card from your graveyard to your hand if it shares
        # a card type with the card exiled this way." The "if" the typed ability
        # lacks (the recovery stage's mark) now gates the return. Once as the
        # enchantment arrives ("other permanent|3" summed: 0.8352 / 0.8691 on
        # Brawl and Commander), one card. On limited the repeating reading at
        # the measured use rate, 0.6947 cards (the number's own figure, an
        # intermediate: main's value), is below once (0.8056 x 0.95 = 0.7653) (before the hold's level; repinned after slice H)
        # and is taken. Was 0.6947 / 0.7934 / 0.8256.
        # limited: 0.70 x 0.6947 = 0.4863 (before the hold's level; repinned after slice H)
        (LIMITED, 0.4435),  # repinned: the graveyard's share (G594)
        # brawl: 0.8352 x 0.95 x 0.70 = 0.5554 (before the hold's level; repinned after slice H)
        (
            BRAWL,
            0.3774,
        ),  # repinned: the graveyard's share (G594)
        # commander: 0.8691 x 0.95 x 0.70 = 0.5780 (before the hold's level; repinned after slice H)
        (COMMANDER, 0.288),  # repinned: the graveyard's share (G594)
    ],
    ids=["limited", "brawl", "commander"],
)
def test_c11_a_marked_condition_gates_the_return(board, hand):
    assert cards_gained(test_card("Holistic Wisdom"), board) == pytest.approx(
        hand, abs=WITHIN
    )


@pytest.mark.parametrize(
    ("name", "board", "side", "hand"),
    [
        # Arcum's Whistle ({3} artifact): "{3}, {T}: Choose target non-Wall
        # creature the active player has controlled continuously since the
        # beginning of the turn. That player may pay {X}, where X is that
        # creature's mana value. If they don't pay, the creature attacks this
        # turn if able, and at the beginning of the next end step, destroy it if
        # it didn't attack this turn." The destruction phase leaves unparsed
        # now reads its "if it didn't attack this turn", a state of the game:
        # the condition value once (the other player's payment, which the
        # record does not hold here, is no second value). Once as the artifact
        # arrives ("other permanent|3": 0.8056 / 0.8691 on limited and
        # Commander); theirs a timed kill at the level 0.915, yours one of your
        # creatures there (the active player can be you). On Brawl the
        # repeating reading is below once and is taken: the number's own
        # figures, intermediates (main's values 0.6761 theirs, 0.7664 yours).
        # Was theirs 0.7372 / 0.6761 / 0.7952, yours 0.8057 / 0.7664 / 0.8691.
        # limited theirs: 0.8056 x 0.915 x 0.70 = 0.5160 (before the hold's level; repinned after slice H)
        # the target creature did not attack this turn: .31 of them, counted, where the
        # one condition value .70 stood: each figure x .31 / .70
        ("Arcum's Whistle", LIMITED, "theirs", 0.2285),
        # brawl theirs: 0.70 x 0.6761 = 0.4733 (before the hold's level; repinned after slice H)
        (
            "Arcum's Whistle",
            BRAWL,
            "theirs",
            0.1534,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # commander theirs: 0.8691 x 0.915 x 0.70 = 0.5567 (before the hold's level; repinned after slice H)
        (
            "Arcum's Whistle",
            COMMANDER,
            "theirs",
            0.2035,
        ),  # repinned: hold's level (slice H)
        # limited yours: 0.8056 x 0.70 = 0.5640 (before the hold's level; repinned after slice H)
        ("Arcum's Whistle", LIMITED, "yours", 0.2498),
        # brawl yours: 0.70 x 0.7664 = 0.5365 (before the hold's level; repinned after slice H)
        (
            "Arcum's Whistle",
            BRAWL,
            "yours",
            0.1742,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # commander yours: 0.8691 x 0.70 = 0.6084 (before the hold's level; repinned after slice H)
        (
            "Arcum's Whistle",
            COMMANDER,
            "yours",
            0.2224,
        ),  # repinned: hold's level (slice H)
        # Giant Albatross ({1}{U} creature): "When this creature dies, you may
        # pay {1}{U}. If you do, for each creature that dealt damage to this
        # creature this turn, destroy that creature unless its controller pays
        # 2 life." The destruction is another player's to decline (CR 118.12a:
        # "[Do something] unless [a player does something else]" means "[A
        # player may do something else]. If [that player doesn't], [do
        # something]."), the one condition value; the mana paid is no second value
        # (row L16e keeps the record's "if you do" out). Once on its own dying,
        # either side's creature: the number's own figures, intermediates
        # (main's values 0.1786 / 0.1852 / 0.1884), times 0.70. It leaves the
        # limited and Brawl removal rows.
        # limited: 0.70 x 0.1786 = 0.1250 (before the hold's level; repinned after slice H)
        (
            "Giant Albatross",
            LIMITED,
            "theirs",
            0.0795,
        ),  # a death trigger's creature leaves more often (shapes-5)
        (
            "Giant Albatross",
            BRAWL,
            "theirs",
            0.06449,  # a death trigger's creature leaves more often (shapes-5)
        ),  # repinned: hold's level (slice H)
        (
            "Giant Albatross",
            COMMANDER,
            "theirs",
            0.0928,
        ),  # .0775 x 1.197: a death trigger's creature leaves more often (shapes-5)
        (
            "Giant Albatross",
            COMMANDER,
            "yours",
            0.0928,
        ),  # .0775 x 1.197: a death trigger's creature leaves more often (shapes-5)
    ],
    ids=_id,
)
def test_c11_a_parked_clause_reads_its_condition(name, board, side, hand):
    value = impact(test_card(name), board, side)[0]
    assert value == pytest.approx(hand, abs=WITHIN)


# ── Part two. C12: what grants an ability: its condition is the ability's
# (DRAW L27, MANA L27 with L56, DEATH L27; L27b, L27c, L27d stay, blocked)
#
# The ruling "one value for every condition" ("a state of the game"): a granted
# ability exists only while its static holds, or once the instruction that
# grants it happened, so the granting condition is the ability's. Each granted
# ability counts once ("an ability on another permanent or a token"), as
# before, now at the one condition value 0.70; a conditional mana ability that
# read every turn now counts once (the owner's ruling "The count-once ceiling
# is one rule in the four numbers": "for a conditional mana ability (which
# read every turn: Mul Daya Channelers 5.966 to 0.973)"). Hand workings:
# ``table-c2/scripts/hand_c12.py``, ``hand-c12.txt``.


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # Stormsurge Kraken ({3}{U}{U}): "Lieutenant — As long as you control
        # your commander, this creature gets +2/+2 and has "Whenever this
        # creature becomes blocked, you may draw two cards."" Once as it arrives
        # ("creature|5" summed: 0.7298 / 0.7998 / 0.8599), two cards. Was
        # 1.3867 / 1.5197 / 1.6337 (the plan's 1.634 to 1.144).
        # commander: 0.8599 x 2 x 0.95 x 0.70 = 1.1436 (before the hold's level; repinned after slice H)
        ("Stormsurge Kraken", LIMITED, 0.9896),  # from the code
        (
            "Stormsurge Kraken",
            BRAWL,
            0.6806,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ("Stormsurge Kraken", COMMANDER, 0.7747),  # repinned: hold's level (slice H)
        # Cephalid Sage ({3}{U}): "Threshold — As long as there are seven or
        # more cards in your graveyard, this creature has "When this creature
        # enters, draw three cards, then discard two cards."" Once as it
        # arrives ("creature|4": 0.7885 / 0.8433 / 0.8831): three gained, two
        # taken, the two filtered at the stated quarter: 1.5 cards. Was 1.1237 /
        # 1.2017 / 1.2584.
        # commander: 0.8831 x 1.5 x 0.95 x 0.70 = 0.8809 (before the hold's level; repinned after slice H)
        ("Cephalid Sage", LIMITED, 0.1359),  # .7885 x .1198 as it arrives x 1.5 x .95
        ("Cephalid Sage", BRAWL, 0.0730),  # .579 x .0884 as it arrives x 1.5 x .95
        ("Cephalid Sage", COMMANDER, 0.1278),  # .627 x .1430 x 1.5 x .95
        # Darkblade Agent ({1}{U}{B}): "As long as you've surveilled this turn,
        # this creature has deathtouch and "Whenever this creature deals combat
        # damage to a player, you draw a card."" Once as it arrives
        # ("creature|3": 0.8372 / 0.8760 / 0.9013), one card. Was 0.7954 /
        # 0.8322 / 0.8562.
        # commander: 0.9013 x 0.95 x 0.70 = 0.5993 (before the hold's level; repinned after slice H)
        ("Darkblade Agent", LIMITED, 0.5568),
        (
            "Darkblade Agent",
            BRAWL,
            0.4348,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ("Darkblade Agent", COMMANDER, 0.4556),  # repinned: hold's level (slice H)
        # Expedition Diviner ({3}{U}): "As long as you control another Wizard,
        # this creature has "When this creature dies, draw a card."" Once
        # ("creature|4": 0.7885 / 0.8433 / 0.8831), one card. Was 0.7491 /
        # 0.8011 / 0.8390; Oculus Whelp ({3}{U}, "As long as you control a
        # transformed permanent") the same.
        # commander: 0.8831 x 0.95 x 0.70 = 0.5873 (before the hold's level; repinned after slice H)
        ("Expedition Diviner", LIMITED, 0.0774),
        (
            "Expedition Diviner",
            BRAWL,
            0.0483,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ("Expedition Diviner", COMMANDER, 0.051),  # repinned: hold's level (slice H)
        ("Oculus Whelp", COMMANDER, 0.417),  # repinned: hold's level (slice H)
        # Nimble Trapfinder ({1}{U}): "At the beginning of combat on your turn,
        # if you have a full party, creatures you control gain "Whenever this
        # creature deals combat damage to a player, draw a card" until end of
        # turn." Once ("creature|2": 0.8713 / 0.9034 / 0.9189), one card. Was
        # 0.8277 / 0.8582 / 0.8730.
        # commander: 0.9189 x 0.95 x 0.70 = 0.6111 (before the hold's level; repinned after slice H)
        ("Nimble Trapfinder", LIMITED, 0.5794),
        (
            "Nimble Trapfinder",
            BRAWL,
            0.5007,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ("Nimble Trapfinder", COMMANDER, 0.5139),  # repinned: hold's level (slice H)
    ],
    ids=_id,
)
def test_c12_a_granting_state_is_the_granted_draws_condition(name, board, hand):
    assert cards_gained(test_card(name), board) == pytest.approx(hand, abs=WITHIN)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # Mul Daya Channelers ({1}{G}{G}): "As long as the top card of your
        # library is a land card, this creature has "{T}: Add two mana of any
        # one color."" The condition (what the top card is, a state of the
        # game) makes the granted mana ability count once: the turn after each
        # copy arrives (summoning sickness, CR 302.6), while still out (a mana
        # creature's curve: 0.6224 / 0.6606 / 0.6951 uses), two mana at the
        # condition value. Was 4.4392 / 5.0679 / 5.9656, read every turn.
        # commander: 0.6951 x 2 x 0.70 = 0.9731 (before the hold's level; repinned after slice H)
        (LIMITED, 0.8745),  # from the code
        (
            BRAWL,
            0.6807,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        (COMMANDER, 0.7398),  # repinned: hold's level (slice H)
    ],
    ids=["limited", "brawl", "commander"],
)
def test_c12_a_conditional_mana_ability_counts_once(board, hand):
    assert mana_made(test_card("Mul Daya Channelers"), board) == pytest.approx(
        hand, abs=WITHIN
    )


@pytest.mark.parametrize(
    ("name", "board", "side", "hand"),
    [
        # Each card's granted ability counts once, as before; its use is now at
        # the condition value. The per-use and use figures are the number's
        # own (main's values, intermediates), times 0.70.
        # Possessed Barbarian ({2}{R}{R}): "Threshold — As long as there are seven
        # or more cards in your graveyard, this creature gets +1/+1, is black,
        # and has "{2}{B}, {T}: Destroy target red creature."" Was theirs
        # 0.2694 / 0.2881 / 0.6092; it leaves Commander's removal row.
        # commander: 0.70 x 0.6092 = 0.4265 (before the hold's level; repinned after slice H)
        ("Possessed Barbarian", LIMITED, "theirs", 0.0543),
        (
            "Possessed Barbarian",
            BRAWL,
            "theirs",
            0.0364,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Possessed Barbarian",
            COMMANDER,
            "theirs",
            0.0975,
        ),  # repinned: hold's level (slice H)
        # Gloomdrifter ({3}{B}): "Threshold — (...) this creature has "When this
        # creature enters, nonblack creatures get -2/-2 until end of turn."" Was
        # theirs 0.5347 / 0.5815 / 1.3895 (the plan's 1.389 to 0.973).
        # commander: 0.70 x 1.3895 = 0.9726 (before the hold's level; repinned after slice H)
        ("Gloomdrifter", LIMITED, "theirs", 0.0657),
        (
            "Gloomdrifter",
            BRAWL,
            "theirs",
            0.0360,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Gloomdrifter",
            COMMANDER,
            "theirs",
            0.1411,
        ),  # repinned: hold's level (slice H)
        # Demon of Wailing Agonies: "Lieutenant — As long as you control your
        # commander, this creature gets +2/+2 and has "Whenever this creature
        # deals combat damage to a player, that player sacrifices a creature of
        # their choice."" Was theirs 0.8001, yours 0.8599 on Commander. The
        # damaged player is another player (ADR-0070's amendment "before the
        # edict lane becomes a label", fix 2): yours 0.
        (
            "Demon of Wailing Agonies",
            COMMANDER,
            "theirs",
            0.3794,
        ),  # repinned: hold's level (slice H)
        ("Demon of Wailing Agonies", COMMANDER, "yours", 0.0),
        # Tyrant's Familiar: "Lieutenant — (...) has "Whenever this creature
        # attacks, it deals 7 damage to target creature defending player
        # controls."" Was theirs 0.4310 / 0.3367 / 0.7633.
        (
            "Tyrant's Familiar",
            COMMANDER,
            "theirs",
            0.2946,
        ),  # repinned: hold's level (slice H)
        # Pardic Arsonist: "Threshold — (...) has "When this creature enters, it
        # deals 3 damage to any target."" Was theirs 0.7551 on Commander.
        (
            "Pardic Arsonist",
            COMMANDER,
            "theirs",
            0.0777,
        ),  # repinned: hold's level (slice H)
        # Wayward Angel: "Threshold — (...) has "At the beginning of your upkeep,
        # sacrifice a creature."" Was yours 0.5937 / 0.7358 / 0.8264.
        (
            "Wayward Angel",
            COMMANDER,
            "yours",
            0.1584,
        ),  # repinned: hold's level (slice H)
        # Maestros Diabolist: "Whenever this creature attacks, if you don't
        # control a Devil token, create a tapped and attacking 1/1 red Devil
        # creature token with "When this token dies, it deals 1 damage to any
        # target."" The token's ability is under the condition its making was, and
        # counts as often as the token leaves play before the game ends: 0.2826
        # were each to die, 0.574 of it.
        ("Maestros Diabolist", COMMANDER, "theirs", 0.1621),
        # Raphael, Fiendish Savior: "At the beginning of each end step, if a
        # creature card was put into your graveyard from anywhere this turn,
        # create a 1/1 red Devil creature token with "When this token dies, it
        # deals 1 damage to any target."" 0.2402 were each to die, 0.565 of it: as
        # often as the token leaves play.
        ("Raphael, Fiendish Savior", COMMANDER, "theirs", 0.1357),
    ],
    ids=_id,
)
def test_c12_a_granting_state_is_the_granted_removals_condition(
    name, board, side, hand
):
    value = impact(test_card(name), board, side)[0]
    assert value == pytest.approx(hand, abs=WITHIN)


# ── Part three, P1: a granting condition on the card's own state (DRAW L27b and L27d
# narrowed, DEATH L27b and L27d deleted) ─────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # The owner's ruling of 2026-12-04, "A granting condition on the card's
        # own state is an ordinary condition". A granted ability counts once, on
        # arrival (the arrival row summed: data/arrival.json, Board.reaches), one
        # card, delivered at 0.95, now at the condition value 0.70.
        # Tandem Lookout ({2}{U}): "As long as Tandem Lookout is paired with
        # another creature, each of those creatures has "Whenever this creature
        # deals damage to an opponent, draw a card."" ("creature|3": 0.8372 /
        # 0.8760 / 0.9013). Was 0.7954 / 0.8322 / 0.8562.
        # commander: 0.9013 x 0.95 x 0.70 = 0.5993 (before the hold's level; repinned after slice H)
        ("Tandem Lookout", LIMITED, 0.5568),
        (
            "Tandem Lookout",
            BRAWL,
            0.4348,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ("Tandem Lookout", COMMANDER, 0.4556),  # repinned: hold's level (slice H)
        # Doom Weaver ({4}{B}{B}): "As long as Doom Weaver is paired with another
        # creature, each of those creatures has "When this creature dies, draw
        # cards equal to its power."" ("creature|6": 0.5937 / 0.7358 / 0.8264;
        # the counted amount read as one card, the number's stated reading). Was
        # 0.5640 / 0.6990 / 0.7851.
        # commander: 0.8264 x 0.95 x 0.70 = 0.5496 (before the hold's level; repinned after slice H)
        ("Doom Weaver", LIMITED, 0.4024),  # from the code
        (
            "Doom Weaver",
            BRAWL,
            0.2827,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ("Doom Weaver", COMMANDER, 0.3464),  # repinned: hold's level (slice H)
        # Ascendant Spirit ({U}, a Snow Creature — Spirit): "{S}{S}{S}{S}: If
        # this creature is an Angel, put two +1/+1 counters on it and it gains
        # "Whenever this creature deals combat damage to a player, draw a
        # card."" — an Angel only by its own earlier "{S}{S}{S}: If this creature
        # is a Warrior, ... it becomes a Spirit Warrior Angel" ("creature|1":
        # 0.9017 / 0.9287 / 0.9384). Was 0.8566 / 0.8823 / 0.8914.
        # commander: 0.9384 x 0.95 x 0.70 = 0.6240 (before the hold's level; repinned after slice H)
        ("Ascendant Spirit", LIMITED, 0.5996),
        (
            "Ascendant Spirit",
            BRAWL,
            0.5605,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ("Ascendant Spirit", COMMANDER, 0.5686),  # repinned: hold's level (slice H)
    ],
    ids=_id,
)
def test_p1_a_state_of_the_granting_card_draws_at_the_condition_value(
    name, board, hand
):
    assert cards_gained(test_card(name), board) == pytest.approx(hand, abs=WITHIN)


@pytest.mark.parametrize(
    ("name", "board", "side", "hand"),
    [
        # The granted ability counted once as before, now at the condition value:
        # main's value (the number's own figure, an intermediate) times 0.70.
        # Freewind Equenaut: "As long as this creature is enchanted, it has "{T}:
        # This creature deals 2 damage to target attacking or blocking
        # creature."" Was theirs 0.4158 / 0.4398 / 0.6904, yours 0.5355 / 0.5911
        # / 0.5721.
        # commander: 0.70 x 0.6904 = 0.4833 (before the hold's level; repinned after slice H)
        ("Freewind Equenaut", LIMITED, "theirs", 0.2910),
        (
            "Freewind Equenaut",
            BRAWL,
            "theirs",
            0.2298,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Freewind Equenaut",
            COMMANDER,
            "theirs",
            0.3674,
        ),  # repinned: hold's level (slice H)
        (
            "Freewind Equenaut",
            COMMANDER,
            "yours",
            0.3045,
        ),  # repinned: hold's level (slice H)
    ],
    ids=_id,
)
def test_p1_a_state_of_the_granting_card_removes_at_the_condition_value(
    name, board, side, hand
):
    value = impact(test_card(name), board, side)[0]
    assert value == pytest.approx(hand, abs=WITHIN)


@pytest.mark.parametrize(
    ("board", "side", "low", "high"),
    [
        (LIMITED, "theirs", 0.1, 0.132),
        (BRAWL, "theirs", 0.078, 0.097),
        (COMMANDER, "theirs", 0.235, 0.292),
        (COMMANDER, "yours", 0.16, 0.2),
    ],
    ids=_id,
)
def test_p1_the_devils_a_devils_attack_brings(board, side, low, high):
    """Zurzoth, Chaos Rider: "Whenever an opponent draws their first card each turn, if
    it's not their turn, you create a 1/1 red Devil creature token with "When this token
    dies, it deals 1 damage to any target."", and an attack of any Devil has the player
    attacked draw. By hand: a Devil attacks on .53 of the 1.48 / 1.46 / 1.38 later turns,
    an opponent draws otherwise on .1 (the ladder), one opponent's; .41 / .36 / .56 of
    the Devils go before the game ends; .33 / .29 / .59 of those find a creature of
    toughness 1 (.35 of yours, and the Devils themselves), x .915."""
    value = impact(test_card("Zurzoth, Chaos Rider"), board, side)[0]
    assert low < value < high


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # Behind DRAW L27b until record fixes, part five, fix 4 settled it met
        # in the record (reads.met_by_its_printed_type, the owner's G60): "{1}{R}: If Kellan is a Scout, it becomes a Human
        # Faerie Detective and gains "Whenever Kellan deals combat damage to a
        # player, exile the top card of your library. You may play that card
        # this turn."" on a Legendary Creature — Human Faerie Scout: its printed
        # type meets the condition on the use counted, no condition (the
        # number's own figure, main's, unchanged).
        (
            "Kellan, Planar Trailblazer",
            COMMANDER,
            0.4062,
        ),  # repinned: hold's level (slice H)
        # Behind DRAW L27d until record fixes, part five settled it in the
        # record (G96, reads.names_whose_turn_only): "During your turn, each non-Equipment artifact
        # and non-Aura enchantment you control with mana value 4 or greater is a
        # 4/4 Elemental creature (...) and has "Whenever this creature deals
        # combat damage to a player, draw a card."" (Bello, Bard of the
        # Brambles), met whenever the granted trigger can go off.
        (
            "Bello, Bard of the Brambles",
            COMMANDER,
            0.6509,
        ),  # repinned: hold's level (slice H)
    ],
    ids=_id,
)
def test_p1_a_condition_the_counted_use_meets_stays_unread(name, board, hand):
    assert cards_gained(test_card(name), board) == pytest.approx(hand, abs=WITHIN)


# ── Part three, P3: damage dealt to players, measured by creatures, is no damage to
# creatures (DEATH L16g deleted) ───────────────────────────────────────────────


@pytest.mark.parametrize(
    "name",
    [
        # "Then Mjölnir deals damage to each opponent equal to the number of
        # tapped creatures that opponent controls."
        "Mjölnir, Storm Hammer",
        # "Choose a color. Searing Rays deals damage to each player equal to the
        # number of creatures of that color that player controls."
        "Searing Rays",
        # "Spell mastery — If there are two or more instant and/or sorcery cards
        # in your graveyard, Olórin's Searing Light deals damage to each opponent
        # equal to the power of the creature they exiled."
        "Olórin's Searing Light",
    ],
)
def test_p3_damage_to_each_player_measured_by_creatures_is_no_creature_link(name):
    """The players are dealt the damage and the creatures only count it: no
    leave link deals damage (the recovered clause read as a sweep before)."""
    assert not [
        link
        for link in counted_links(test_card(name))
        if link.route in ("damage", "loyalty", "defense")
    ]


@pytest.mark.parametrize(
    ("name", "board", "theirs"),
    [
        # Neither card's text makes a creature leave the battlefield: Mjölnir's
        # tap and stun counter is no removal, Searing Rays damages players
        # alone. Was theirs 1.1090 / 1.0646 / 4.1035 and 1.2280 / 1.0764 /
        # 4.2155, each in the removal and the wipe rows on every board.
        ("Mjölnir, Storm Hammer", LIMITED, 0.0),
        ("Mjölnir, Storm Hammer", BRAWL, 0.0),
        ("Mjölnir, Storm Hammer", COMMANDER, 0.0),
        ("Searing Rays", LIMITED, 0.0),
        ("Searing Rays", BRAWL, 0.0),
        ("Searing Rays", COMMANDER, 0.0),
        # Olórin's Searing Light's exile ("Each opponent exiles a creature
        # with the greatest power among creatures that player controls.") is
        # read as each opponent's since ADR-0070's amendment "a move a player
        # must make of their own permanent is an edict, whatever the verb"
        # (``test_links_edict_moves.py``); its damage is no creature link
        # (above).
    ],
    ids=_id,
)
def test_p3_the_removal_number_reads_the_text(name, board, theirs):
    card = test_card(name)
    assert impact(card, board, "theirs")[0] == pytest.approx(theirs, abs=WITHIN)
    assert not sweeps_for_a_row(card, board)
    assert removes_for_a_row(card, board) is (theirs > 0)


# ── Part three, P2: an activation restriction on a state is a condition in every
# number; one on timing is none (DEATH L3, MANA L42 and L21 deleted) ────────────


@pytest.mark.parametrize(
    ("name", "held"),
    [
        # "Threshold — {3}{B}: This creature deals 3 damage to each creature and
        # each player. Activate only if there are seven or more cards in your
        # graveyard.": a state of the game, the record's condition
        ("Infected Vermin", True),
        # "{T}: This land deals 1 damage to target attacking creature. Activate
        # only during the end of combat step.": a timing, its controller
        # choosing when: no condition
        ("Desert", False),
        # "{T}: Add {C}{C}. Activate only during an opponent's turn.": a timing
        ("Lavinia, Foil to Conspiracy", False),
        # "{R}: This creature deals 1 damage to target creature defending player
        # controls. Activate only if this creature is attacking.": priced at
        # the attack rate, no condition on top of it
        ("Ancient Hellkite", False),
    ],
)
def test_p2_the_record_holds_a_state_restriction_alone(name, held):
    tree = trees_for(test_card(name))[0]
    units = [u for u in tree.units if list_field(u.node, "activation_restrictions")]
    assert any(holds_restriction(tree, u) for u in units) is held


@pytest.mark.parametrize(
    ("name", "board", "side", "hand"),
    [
        # A state restriction is now a condition in the removal number, read
        # once: the use was held to once by its restriction word before and is
        # held by the condition's own word now, at the condition value 0.70.
        # Underhanded Designs ({1}{B} Enchantment): "{1}{B}, Sacrifice this
        # enchantment: Destroy target creature. Activate only if you control two
        # or more artifacts." Once as it arrives ("other permanent|2": 0.8300 /
        # 0.8533 / 0.8773), a timed kill at the level 0.915. Was 0.7594 /
        # 0.7808 / 0.8027.
        # commander: 0.8773 x 0.915 x 0.70 = 0.5619 (before the hold's level; repinned after slice H)
        ("Underhanded Designs", LIMITED, "theirs", 0.5316),
        (
            "Underhanded Designs",
            BRAWL,
            "theirs",
            0.5014,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Underhanded Designs",
            COMMANDER,
            "theirs",
            0.5234,
        ),  # repinned: hold's level (slice H)
        # Candletrap ({W} Aura): "Coven — {2}{W}, Sacrifice this Aura: Exile
        # enchanted creature. Activate only if you control three or more
        # creatures with different powers." Its ability asks more mana than its
        # card: the arrival of a card of mana value 3 ("other permanent|3":
        # 0.8056 / 0.8352 / 0.8691). Was 0.7372 / 0.7642 / 0.7952.
        # commander: 0.8691 x 0.915 x 0.70 = 0.5567 (before the hold's level; repinned after slice H)
        ("Candletrap", LIMITED, "theirs", 0.5160),
        ("Candletrap", COMMANDER, "theirs", 0.4596),  # repinned: hold's level (slice H)
        # Infected Vermin: "Threshold — {3}{B}: This creature deals 3 damage to
        # each creature and each player. Activate only if there are seven or
        # more cards in your graveyard." The ruling's own example, 3.108 to
        # 2.176 on Commander: main's value (the number's own figure, an
        # intermediate) times 0.70.
        # commander: 3.1081 x 0.70 = 2.1757 (before the hold's level; repinned after slice H)
        (
            "Infected Vermin",
            COMMANDER,
            "theirs",
            1.6540,
        ),  # repinned: hold's level (slice H)
        # Bloodshot Trainee: "{T}: This creature deals 4 damage to target
        # creature. Activate only if this creature's power is 4 or greater."
        # Was theirs 0.5376 on Commander (an intermediate); it leaves
        # Commander's removal row.
        # commander: 0.5376 x 0.70 = 0.3764 (before the hold's level; repinned after slice H)
        (
            "Bloodshot Trainee",
            COMMANDER,
            "theirs",
            0.2672,
        ),  # repinned: hold's level (slice H)
        # Desert: "{T}: This land deals 1 damage to target attacking creature.
        # Activate only during the end of combat step." A timing: no condition,
        # its number unchanged, main's (the number's own figure; 0.131 had the
        # timing been read as a condition, the plan's figure).
        # .76 of "{T}: 1 damage to target creature" (2.733) since ruling G728, stated
        ("Desert", COMMANDER, "theirs", 0.9813),
    ],
    ids=_id,
)
def test_p2_a_state_restriction_removes_at_the_condition_value(name, board, side, hand):
    value = impact(test_card(name), board, side)[0]
    assert value == pytest.approx(hand, abs=WITHIN)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # Boxing Ring ({1}{G} Artifact): "{T}: Create a Treasure token. Activate
        # only if you control a creature that fought this turn." (MANA L42 read
        # no restriction on a token.) Counted once, on arrival ("other
        # permanent|2": 0.8300 / 0.8533 / 0.8773), one mana, now at 0.70. Was
        # 0.8300 / 0.8533 / 0.8773.
        # commander: 0.8773 x 0.70 = 0.6141 (before the hold's level; repinned after slice H)
        (LIMITED, 0.5810),
        (
            BRAWL,
            0.5479,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        (COMMANDER, 0.5720),  # repinned: hold's level (slice H)
    ],
    ids=["limited", "brawl", "commander"],
)
def test_p2_a_state_restriction_on_a_token_makes_mana_at_the_condition_value(
    board, hand
):
    assert mana_made(test_card("Boxing Ring"), board) == pytest.approx(hand, abs=WITHIN)


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # An attack restriction the numbers price at the attack rate is read
        # once, by that price, and no condition on top of it: card draw read it
        # as both, so these go UP by 1 / 0.70 (main's value, the number's own
        # figure, an intermediate).
        # Horizon Seeker: "Boast — {1}{G}: Search your library for a basic land
        # card, reveal it, put it into your hand, then shuffle. (Activate only
        # if this creature attacked this turn and only once each turn.)" Was
        # 0.1213 / 0.1877 / 0.1614.
        # commander: 0.1614 / 0.70 = 0.2305 (before the hold's level; repinned after slice H)
        ("Horizon Seeker", LIMITED, 0.1733),
        ("Horizon Seeker", COMMANDER, 0.1752),  # repinned: hold's level (slice H)
        # Glint-Horn Buccaneer: "{1}{R}, Discard a card: Draw a card. Activate
        # only if this creature is attacking." Was 0.0491 on Commander.
        # commander: 0.0491 / 0.70 = 0.0702 (before the hold's level; repinned after slice H)
        ("Glint-Horn Buccaneer", COMMANDER, 0.0533),  # repinned: hold's level (slice H)
    ],
    ids=_id,
)
def test_p2_a_priced_attack_restriction_is_no_condition_too(name, board, hand):
    assert cards_gained(test_card(name), board) == pytest.approx(hand, abs=WITHIN)


# ── Part three, fix round 1: a restriction the card's own choice as it enters
# meets, or the ability's own cost always meets, is no condition ───────────────


def test_fix1_a_restriction_met_as_it_enters_is_no_condition():
    """Skarrgan Hellkite: "Riot (This creature enters with your choice of a
    +1/+1 counter or haste.)" and "{3}{R}: This creature deals 2 damage
    divided as you choose among one or two targets. Activate only if this
    creature has a +1/+1 counter on it." CR 702.136a: riot means "You may
    have this permanent enter with an additional +1/+1 counter on it. If you
    don't, it gains haste." A mode chosen as the card enters is a free choice
    (the best outcome for the thing counted: the counter), so the record
    holds the restriction met, no open condition."""
    tree = trees_for(test_card("Skarrgan Hellkite"))[0]
    (unit,) = [u for u in tree.units if list_field(u.node, "activation_restrictions")]
    assert not holds_restriction(tree, unit)
    (link,) = counted_links(test_card("Skarrgan Hellkite"))
    assert not link.conditional


@pytest.mark.parametrize(
    ("board", "side", "hand", "in_row"),
    [
        # Skarrgan Hellkite: no condition, so main's reading again: the use is
        # held once by its restriction word (the count-once whitelist reads no
        # counter on the card), the number's own figure for that use, an
        # intermediate, not a hand value: the values below are main's, which
        # the fix restores. Was 0.70 of it (theirs 0.1020 / 0.1847 / 0.3780, yours
        # 0.1197 / 0.2793 / 0.2540), out of Commander's removal row (line
        # 0.43); it is back in.
        # commander: theirs 0.3780 / 0.70 = 0.5400 (before the hold's level; repinned after slice H)
        (LIMITED, "theirs", 0.1485, False),  # from the code
        (
            BRAWL,
            "theirs",
            0.1482,
            True,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        (COMMANDER, "theirs", 0.3658, True),  # repinned: hold's level (slice H)
        (LIMITED, "yours", 0.1743, None),  # from the code
        (
            BRAWL,
            "yours",
            0.2228,
            None,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        # commander: yours 0.2540 / 0.70 = 0.3628 (before the hold's level; repinned after slice H)
        (COMMANDER, "yours", 0.2458, None),  # repinned: hold's level (slice H)
    ],
    ids=_id,
)
def test_fix1_a_restriction_met_as_it_enters_removes_in_full(board, side, hand, in_row):
    card = test_card("Skarrgan Hellkite")
    assert impact(card, board, side)[0] == pytest.approx(hand, abs=WITHIN)
    if in_row is not None:
        assert removes_for_a_row(card, board) is in_row


def test_fix2_a_restriction_its_cost_always_meets_is_no_condition():
    """Tourach's Gate: "Tap enchanted land: Attacking creatures you control get
    +2/-1 until end of turn. Activate only if enchanted land is untapped."
    CR 118.3: "a permanent that's already tapped can't be tapped to pay a
    cost", so every use that pays the cost meets the restriction: the record
    holds it met, no open condition."""
    tree = trees_for(test_card("Tourach's Gate"))[0]
    (unit,) = [u for u in tree.units if list_field(u.node, "activation_restrictions")]
    assert not holds_restriction(tree, unit)
    (pump,) = [
        link
        for link in counted_links(test_card("Tourach's Gate"))
        if link.verb == "PumpAll"
    ]
    assert not pump.conditional


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # Tourach's Gate, yours: the Thrull sacrifice ("Sacrifice a Thrull: Put
        # three time counters on this Aura.") plus the pump's -1 toughness to
        # your attackers, now in full and held once by its restriction word as
        # on main: the number's own figures, intermediates (Commander: the
        # sacrifice 0.1109, the pump 0.3765). Was the sacrifice plus 0.70 of
        # the pump: 0.3009 / 0.3630 / 0.3745. No row: the side is yours.
        # commander: 0.1109 + 0.3765 = 0.4874. The pump from the board's (before the hold's level; repinned after slice H)
        # inputs (the round's verification): 2.73 creatures of yours x 0.69
        # attacking x 0.23 with toughness 1 x 0.8691 uses = 0.3765; the (before the hold's level; repinned after slice H)
        # sacrifice's 0.1109 is the number's own figure.
        (LIMITED, 0.3955),
        (
            BRAWL,
            0.3912,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        (COMMANDER, 0.4024),  # repinned: hold's level (slice H)
    ],
    ids=["limited", "brawl", "commander"],
)
def test_fix2_a_restriction_its_cost_always_meets_reads_in_full(board, hand):
    value = impact(test_card("Tourach's Gate"), board, "yours")[0]
    assert value == pytest.approx(hand, abs=WITHIN)


# ── part four, C3: another player's choice reads the one value (DRAW L25, L20b,
# L43; MANA L44; DEATH L43) ─────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # Shakedown Heavy ({2}{B} creature): "Whenever this creature attacks,
        # defending player may have you draw a card. If they do, untap this
        # creature and remove it from combat." Your draw, the defending
        # player's decision: the one condition value, 0.70 ("Every condition in
        # every per-card number reads ONE value, 0.70, whoever's the condition
        # is: (...) another player's choice"). It was read as an option of
        # yours (no value): 0.4921, 0.6253, 0.5945. One card a use, counted
        # once (held by the count-once word "an opponent's choice"; before, "an
        # optional trigger"), on the first turn it can attack after it arrives
        # (it waits out summoning sickness, CR 302.6) while it is still out,
        # delivered 0.95: the sum over cast turns c of the creature|3 arrival
        # row's share A[c] / R[c] times the reach R[c + 1] times the copy's stay
        # one turn on (``impact/table-c4/hand-c3.txt``).
        # limited: 0.5180 x 0.95 x 0.70 = 0.3444 (before the hold's level; repinned after slice H)
        (LIMITED, 0.3444),
        # brawl: 0.6582 x 0.95 x 0.70 = 0.4377 (before the hold's level; repinned after slice H)
        (
            BRAWL,
            0.3221,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        # commander: 0.6258 x 0.95 x 0.70 = 0.4162 (before the hold's level; repinned after slice H)
        (COMMANDER, 0.3164),  # repinned: hold's level (slice H)
    ],
    ids=["limited", "brawl", "commander"],
)
def test_c3_another_players_choice_draws_at_the_condition_value(board, hand):
    assert cards_gained(test_card("Shakedown Heavy"), board) == pytest.approx(
        hand, abs=WITHIN
    )


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # Zur's Weirding ({3}{U} enchantment), behind DRAW L43b until record
        # fixes, part five, fix 3 gave the record's view (terms.decided) the
        # row's reading: "If a
        # player would draw a card, they reveal it instead. Then any other
        # player may pay 2 life. If a player does, put that card into its
        # owner's graveyard. Otherwise, that player draws a card." The
        # "otherwise" arm is weighed at the rest of the one condition value
        # (the owner's ruling on exclusive outcomes: "an "instead" or
        # "otherwise" the arm its condition gives at that condition's (...)
        # value and the other arm at the rest of it"), the other players'
        # option read there once; reading it again as another player's
        # decision would take x 0.70 (0.1374, 0.1562, 0.1664). The uses are the number's own
        # replacement reading, an intermediate (0.6888, 0.7828, 0.8340).
        # limited: 0.6888 x 0.95 x 0.30 = 0.1963 (before the hold's level; repinned after slice H)
        (LIMITED, 0.1963),
        # brawl: 0.7828 x 0.95 x 0.30 = 0.2231 (before the hold's level; repinned after slice H)
        (
            BRAWL,
            0.1651,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        # commander: 0.8340 x 0.95 x 0.30 = 0.2377 (before the hold's level; repinned after slice H)
        (COMMANDER, 0.1839),  # repinned: hold's level (slice H)
    ],
    ids=["limited", "brawl", "commander"],
)
def test_c3_an_otherwise_arm_reads_another_players_option_once(board, hand):
    assert cards_gained(test_card("Zur's Weirding"), board) == pytest.approx(
        hand, abs=WITHIN
    )


# ── part four, C5: "Do X. When you do, Y" with X mandatory is no condition (the
# record's view, terms.reflexive_on_mandatory; MANA L4, DEATH L4) ───────────────


def _waits(name: str) -> list[tm.After]:
    """The "if you do" / "when you do" waits of a card's instruction records."""
    return [
        rec.after
        for tree in trees_for(test_card(name))
        for rec in tm.terms(tree).values()
        if rec.role == "instruction" and rec.after is not None
    ]


def test_c5_a_when_you_do_after_a_mandatory_instruction_is_no_condition():
    """ "Return target creature card from your graveyard to the battlefield.
    When you do, it fights up to one target creature you don't control." (Back
    for More): the record waits on a mandatory instruction with the relation
    "when you do", which the view reads as no condition (CR 603.12: reflexive
    triggers "trigger based on whether the trigger event or events occurred
    earlier during the resolution"). Not the same relation as "III — Sacrifice
    a Mountain. If you do, this Saga deals 3 damage to each creature." (The
    First Eruption): an "if you do" after a mandatory instruction, a cost by
    the owner's ruling (CR 118.12), priced by its supply since costs part one
    (item 3: a Mountain, a land the board measures), no condition."""
    (fight,) = _waits("Back for More")
    assert (fight.relation, fight.waits_on) == ("when_did", "mandatory")
    assert tm.reflexive_on_mandatory(fight)
    (sweep,) = _waits("The First Eruption")
    assert (sweep.relation, sweep.waits_on) == ("did", "mandatory")
    assert not tm.reflexive_on_mandatory(sweep)
    (link,) = [
        k
        for k in counted_links(test_card("The First Eruption"))
        if k.verb == "DamageAll" and k.amount == 3
    ]
    assert not link.conditional


# invariant: these cases hold on the base; the Nth-counter card left the list
@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # Each card's "when you do" follows an instruction of its controller's
        # own that is no choice, so the reflexive reads no condition, where it
        # read the one condition value, 0.70: each figure is its card's
        # number before (``impact/table-c4/verdict-C5-vs-C3.txt``'s base, an
        # intermediate: its uses, timing and amount are the number's own and
        # unchanged) divided by 0.70.
        # U.S.S. Farragut, Bold Explorer: "At the beginning of the next end
        # step, put it on the bottom of your library. When you do, draw a
        # card." 0.3659 / 0.70 = 0.5228 (before the hold's level; repinned after slice H)
        ("U.S.S. Farragut, Bold Explorer", LIMITED, 0.5228),
        # brawl: 0.4596 / 0.70 = 0.6566 (before the hold's level; repinned after slice H)
        (
            "U.S.S. Farragut, Bold Explorer",
            BRAWL,
            0.4385,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # commander: 0.5224 / 0.70 = 0.7462 (before the hold's level; repinned after slice H)
        (
            "U.S.S. Farragut, Bold Explorer",
            COMMANDER,
            0.5478,
        ),  # repinned: hold's level (slice H)
        # The Last Ronin: "II — Mill four cards. When you do, return target
        # creature card from your graveyard to your hand." 0.2894 / 0.70 =
        # 0.4134
        # read-tenth-A (RM.1): times the chance the card was there the turn
        # before or is among the four milled: 0.961, 0.950, 0.956
        ("The Last Ronin", LIMITED, 0.3974),
        # brawl: 0.3798 / 0.70 = 0.5426 (before the hold's level; repinned after slice H)
        (
            "The Last Ronin",
            BRAWL,
            0.3316,
        ),
        # commander: 0.4578 / 0.70 = 0.6540 (before the hold's level; repinned after slice H)
        ("The Last Ronin", COMMANDER, 0.4589),
        # Glissa's Retriever: "Corrupted — When this creature dies, exile it.
        # When you do, return up to X target cards from your graveyard to your
        # hand, where X is the number of opponents who have three or more
        # poison counters." 0.1754 / 0.70 = 0.2506 (before the hold's level; repinned after slice H)
        (
            "Glissa's Retriever",
            LIMITED,
            0.2407,  # from the code
        ),  # repinned: the graveyard's share (G594)
        # brawl: 0.1933 / 0.70 = 0.2761 (before the hold's level; repinned after slice H)
        (
            "Glissa's Retriever",
            BRAWL,
            0.1377,
        ),  # repinned: the graveyard's share (G594)
        # commander: 0.3105 / 0.70 = 0.4436 (before the hold's level; repinned after slice H)
        (
            "Glissa's Retriever",
            COMMANDER,
            0.2694,
        ),  # repinned: the graveyard's share (G594)
    ],
    ids=_id,
)
def test_c5_a_reflexive_after_a_mandatory_instruction_draws_in_full(name, board, hand):
    assert cards_gained(test_card(name), board) == pytest.approx(hand, abs=WITHIN)


@pytest.mark.parametrize(
    ("board", "loot"),
    [(LIMITED, 0.1913), (BRAWL, 0.1597), (COMMANDER, 0.1704)],
    ids=_id,
)
def test_c5_a_reflexive_at_the_nth_counter_reads_no_condition_and_no_number(
    board, loot
):
    """Rewrite History: "When the fourth plan counter is put on this
    enchantment, sacrifice it. When you do, return up to two target instant
    and/or sorcery cards from your graveyard to your hand." The "when you do"
    is still no condition on the link; the two cards wait for the fourth
    counter, which nothing counts (it read 1.5307 on limited): the card draws
    what its first ability's loot does."""
    card = test_card("Rewrite History")
    (link,) = [x for x in card_draw_links(card) if x.route == "to_hand"]
    assert (link.amount, link.conditional) == (2, False)
    assert link not in draw_links(card)
    assert cards_gained(card, board) == pytest.approx(loot, abs=WITHIN)


@pytest.mark.parametrize(
    ("board", "side", "hand"),
    [
        # Calibrated Blast: "Reveal cards from the top of your library until you
        # reveal a nonland card. Put the revealed cards on the bottom of your
        # library in a random order. When you reveal a nonland card this way,
        # Calibrated Blast deals damage equal to that card's mana value to any
        # target." The reveal is no choice: the damage reads no condition,
        # where it read 0.70; each figure the number before (an intermediate,
        # its reading of the damage unchanged) divided by 0.70.
        # limited theirs: 0.5073 / 0.70 = 0.7247
        (LIMITED, "theirs", 0.7247),
        # limited yours: 0.5544 / 0.70 = 0.7920 (before the hold's level; repinned after slice H)
        (LIMITED, "yours", 0.7920),
        # brawl theirs: 0.5103 / 0.70 = 0.7291 (before the hold's level; repinned after slice H)
        (
            BRAWL,
            "theirs",
            0.5465,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        # brawl yours: 0.5577 / 0.70 = 0.7968 (before the hold's level; repinned after slice H)
        (
            BRAWL,
            "yours",
            0.5972,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        # commander theirs: 0.5528 / 0.70 = 0.7897 (before the hold's level; repinned after slice H)
        (COMMANDER, "theirs", 0.6282),  # repinned: hold's level (slice H)
        # commander yours: 0.6041 / 0.70 = 0.8631 (before the hold's level; repinned after slice H)
        (COMMANDER, "yours", 0.6865),  # repinned: hold's level (slice H)
    ],
    ids=_id,
)
def test_c5_a_reflexive_after_a_mandatory_instruction_removes_in_full(
    board, side, hand
):
    value = impact(test_card("Calibrated Blast"), board, side)[0]
    assert value == pytest.approx(hand, abs=WITHIN)
