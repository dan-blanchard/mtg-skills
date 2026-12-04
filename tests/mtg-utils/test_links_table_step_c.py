"""The table step, phase C (ADR-0070's amendment "the table step, phase C, part
one"): the rows the owner ruled on, deleted one decision at a time, each moving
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

from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, impact
from mtg_utils._analysis.links.mana_impact import mana_made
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
        #   = 3.352
        (LIMITED, 3.352),
        # Brawl: 0.0105 x 8.075 + 0.1005 x 7.083 + 0.0985 x 6.120
        #   + 0.1212 x 5.258 + 0.1211 x 4.595 + 0.0977 x 4.313 + ... = 3.895
        (BRAWL, 3.895),
        # Commander: 0.0175 x 9.437 + 0.0933 x 8.454 + 0.0909 x 7.462
        #   + 0.1143 x 6.469 + 0.1200 x 5.593 + 0.1091 x 4.867 + 0.0900 x 4.284
        #   + 0.0677 x 3.911 + 0.0531 x 3.480 + ... = 4.707
        (COMMANDER, 4.707),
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
        # 0.586, 0.613, 0.631). The trigger's event has no measured rate, so it
        # counts once, in the share of games that reach each turn after the
        # 3-drop arrives; a Treasure is one mana once.
        # Limited: 0.0012 + 0.2557 + 0.1160 + 0.1052 + 0.0946 + 0.0793 + 0.0609
        #   + 0.0436 + 0.0297 + 0.0193 + ... = 0.837 uses, x 1 mana = 0.837
        ("Vaan, Street Thief", LIMITED, 0.837),
        # Brawl: 0.0519 + 0.2454 + 0.1373 + 0.1081 + 0.0866 + 0.0644 + ... = 0.876
        ("Vaan, Street Thief", BRAWL, 0.876),
        # Commander: 0.0866 + 0.2082 + 0.1212 + 0.0988 + 0.0835 + 0.0704 + ...
        #   = 0.901
        ("Vaan, Street Thief", COMMANDER, 0.901),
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
        #   + 0.1052 x 0.671 + 0.0946 x 0.441 + 0.0793 x 0.310 + ... = 0.666
        ("Kellan, the Kid", LIMITED, 0.666),
        # Brawl: 0.0519 x 1.800 + 0.2454 x 1.419 + 0.1373 x 1.002
        #   + 0.1081 x 0.665 + 0.0866 x 0.429 + ... = 0.757
        ("Kellan, the Kid", BRAWL, 0.757),
        # Commander: 0.0866 x 1.799 + 0.2082 x 1.423 + 0.1212 x 1.015
        #   + 0.0988 x 0.682 + 0.0835 x 0.455 + 0.0704 x 0.325 + ... = 0.766
        ("Kellan, the Kid", COMMANDER, 0.766),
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
        #   + 0.0800 + 0.0602 + 0.0426 + 0.0286 + ...) = 0.70 x 2 x 0.8300
        #   = 1.162
        (LIMITED, 1.162),
        # Brawl: 0.70 x 2 x (0.0110 + 0.2027 + 0.1181 + 0.1079 + 0.0945 + ...)
        #   = 0.70 x 2 x 0.8533 = 1.195
        (BRAWL, 1.195),
        # Commander: 0.70 x 2 x (0.0226 + 0.1845 + 0.1086 + 0.0989 + 0.0883
        #   + ...) = 0.70 x 2 x 0.8773 = 1.228
        (COMMANDER, 1.228),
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
        # instead as long as you've completed a dungeon." The -5/-5's dungeon
        # is a state of the game, but the removal number takes the better of
        # the two links under one key and weighs no "instead", so read as a
        # condition the card would count as if no dungeon were ever completed
        # (0.547 / 0.619 / 0.649 theirs): row L32d (the fix round) keeps
        # main's reading, the -5/-5 with no condition, until the number weighs
        # an "instead". One use: the Aura cast, once, in the share of seen
        # copies cast (``data/arrival.json``'s "other permanent|3" summed),
        # aimed at a creature; theirs the level 0.915 times the chance one of
        # the opponents' creatures has toughness 5 or less
        # (``toughness_at_most[5]``) over their pooled spreads, given one is
        # there; yours that chance over your own pooled spread, no level
        # (``table-c1-fix1/scripts/hand_fix1.py``, ``hand-fix1.txt``).
        # Limited theirs: 0.8060 x 0.915 x 0.9921 (share 0.98, one opponent)
        #   = 0.732 (the number's 0.7314: its uses 0.8056)
        (LIMITED, "theirs", 0.7317),
        # Brawl theirs: 0.8352 x 0.915 x 0.9628 (share 0.92) = 0.7358
        (BRAWL, "theirs", 0.7358),
        # Commander theirs: 0.8691 x 0.915 x 0.9857 (share 0.90, three
        #   opponents) = 0.7839
        (COMMANDER, "theirs", 0.7839),
        # Limited yours: 0.8060 x 0.9937 = 0.8009 (the number's 0.8006)
        (LIMITED, "yours", 0.8009),
        # Brawl yours: 0.8352 x 0.9646 = 0.8056
        (BRAWL, "yours", 0.8056),
        # Commander yours: 0.8691 x 0.9659 = 0.8394
        (COMMANDER, "yours", 0.8394),
    ],
    ids=_id,
)
def test_c7_an_instead_upgrade_keeps_its_reading(board, side, hand):
    value = impact(test_card("Precipitous Drop"), board, side)[0]
    assert value == pytest.approx(hand, abs=WITHIN)


# ── C8: a mode chosen as the card enters is a free choice (DRAW, MANA, DEATH L12)
#
# Each card: "As this [permanent] enters, choose [one label] or [another]." (CR
# 614.1c: "Effects that read (...) "As [this permanent] enters (...)" (...) are
# replacement effects.") The ability a label opens no longer reads the one
# condition value, so each figure below is its figure before over 0.70. Each
# such trigger still counts once: the count-once whitelist's word "a
# condition" for an ability's own condition reads the label (outside the
# tables, ``deaths._condition_blockers``), beside its other words. The uses
# below are the number's own over a game (``probe_draw.py``,
# ``probe_leave.py``, ``probe.py`` in ``impact/table-c1``); a card-draw use
# delivers 0.95 (the one delivered share).


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # Frostcliff Siege: "• Jeskai — Whenever one or more creatures you
        # control deal combat damage to a player, draw a card." One card a
        # use: uses 0.8056 / 0.8352 / 0.8691 x 0.95 = 0.765 / 0.793 / 0.826
        # (were 0.536 / 0.555 / 0.578)
        ("Frostcliff Siege", LIMITED, 0.765),
        ("Frostcliff Siege", BRAWL, 0.793),
        ("Frostcliff Siege", COMMANDER, 0.826),
        # Hollowmurk Siege: "• Sultai — Whenever a counter is put on a creature
        # you control, draw a card. This ability triggers only once each
        # turn." 0.8300 / 0.8533 / 0.8773 x 0.95 = 0.789 / 0.811 / 0.833 (were
        # 0.552 / 0.567 / 0.583)
        ("Hollowmurk Siege", LIMITED, 0.789),
        ("Hollowmurk Siege", BRAWL, 0.811),
        ("Hollowmurk Siege", COMMANDER, 0.833),
        # Mirrodin Besieged: "• Phyrexian — At the beginning of your end step,
        # draw a card, then discard a card. (...)" A loot: one card gained, one
        # taken, one filtered at a quarter, 0.25 a use: 0.8056 / 0.8352 /
        # 0.8691 x 0.95 x 0.25 = 0.191 / 0.198 / 0.206 (were 0.134 / 0.139 /
        # 0.145)
        ("Mirrodin Besieged", LIMITED, 0.191),
        ("Mirrodin Besieged", BRAWL, 0.198),
        ("Mirrodin Besieged", COMMANDER, 0.206),
        # Monastery Siege: "• Khans — At the beginning of your draw step, draw
        # an additional card, then discard a card." A loot at your draw step,
        # which the arrival turn has passed: 0.6019 / 0.6170 / 0.6590 x 0.95 x
        # 0.25 = 0.143 / 0.147 / 0.157 (were 0.100 / 0.103 / 0.110)
        ("Monastery Siege", LIMITED, 0.143),
        ("Monastery Siege", BRAWL, 0.147),
        ("Monastery Siege", COMMANDER, 0.157),
        # Outpost Siege: "• Khans — At the beginning of your upkeep, exile the
        # top card of your library. Until end of turn, you may play that
        # card." A play until end of turn, half a card a use (its window):
        # 0.5101 / 0.5643 / 0.6240 x 0.95 x 0.5 = 0.242 / 0.268 / 0.296 (were
        # 0.170 / 0.188 / 0.208)
        ("Outpost Siege", LIMITED, 0.242),
        ("Outpost Siege", BRAWL, 0.268),
        ("Outpost Siege", COMMANDER, 0.296),
        # Palace Siege: "• Khans — At the beginning of your upkeep, return
        # target creature card from your graveyard to your hand." One card a
        # use: 0.4235 / 0.5402 / 0.6160 x 0.95 = 0.402 / 0.513 / 0.585 (were
        # 0.282 / 0.359 / 0.410)
        ("Palace Siege", LIMITED, 0.402),
        ("Palace Siege", BRAWL, 0.513),
        ("Palace Siege", COMMANDER, 0.585),
        # Struggle for Project Purity: "• Brotherhood — At the beginning of
        # your upkeep, each opponent draws a card. You draw a card for each
        # card drawn this way." Your draw, one card a use as the number counts
        # it: 0.5101 / 0.5643 / 0.6240 x 0.95 = 0.485 / 0.536 / 0.593 (were
        # 0.339 / 0.375 / 0.415)
        ("Struggle for Project Purity", LIMITED, 0.485),
        ("Struggle for Project Purity", BRAWL, 0.536),
        ("Struggle for Project Purity", COMMANDER, 0.593),
    ],
    ids=_id,
)
def test_c8_a_label_chosen_as_it_enters_draws_with_no_condition(name, board, hand):
    assert cards_gained(test_card(name), board) == pytest.approx(hand, abs=WITHIN)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # Frontier Siege: "• Khans — At the beginning of each of your main
        # phases, add {G}{G}." Two mana a use, counted once: 2 x 0.6888 /
        # 0.7828 / 0.8340 = 1.378 / 1.566 / 1.668 (were 0.964 / 1.096 / 1.168)
        (LIMITED, 1.378),
        (BRAWL, 1.566),
        (COMMANDER, 1.668),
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
        # control." Uses 0.6888 / 0.7828 / 0.8340 times the creatures a fight
        # takes: theirs x 0.6487 / 0.4588 / 0.9057 = 0.447 / 0.359 / 0.755
        # (were 0.313 / 0.251 / 0.529); yours x 0.7646 / 0.5509 / 0.6796 =
        # 0.527 / 0.431 / 0.567 (were 0.369 / 0.302 / 0.397)
        ("Frontier Siege", LIMITED, "theirs", 0.447),
        ("Frontier Siege", BRAWL, "theirs", 0.359),
        ("Frontier Siege", COMMANDER, "theirs", 0.755),
        ("Frontier Siege", LIMITED, "yours", 0.527),
        ("Frontier Siege", BRAWL, "yours", 0.431),
        ("Frontier Siege", COMMANDER, "yours", 0.567),
        # Outpost Siege: "• Dragons — Whenever a creature you control leaves
        # the battlefield, this enchantment deals 1 damage to any target."
        # Uses 0.6888 / 0.7828 / 0.8340 times the creatures 1 damage takes:
        # theirs x 0.3274 / 0.2903 / 0.5892 = 0.2255 / 0.227 / 0.491 (were
        # 0.158 / 0.159 / 0.344: it enters Commander's removal row); yours x
        # 0.4105 / 0.3530 / 0.3506 = 0.283 / 0.276 / 0.292 (were 0.198 / 0.193
        # / 0.205)
        ("Outpost Siege", LIMITED, "theirs", 0.2255),
        ("Outpost Siege", BRAWL, "theirs", 0.227),
        ("Outpost Siege", COMMANDER, "theirs", 0.491),
        ("Outpost Siege", LIMITED, "yours", 0.283),
        ("Outpost Siege", BRAWL, "yours", 0.276),
        ("Outpost Siege", COMMANDER, "yours", 0.292),
        # Phenomenon Investigators: "• Doubt — At the beginning of your end
        # step, you may return a nonland permanent you own to your hand. If you
        # do, draw a card." A creature of yours returned a use, always one
        # there (the card itself is a nonland permanent you own): uses 0.7885
        # / 0.8433 / 0.8831 x 1 = 0.789 / 0.843 / 0.883 (were 0.552 / 0.590 /
        # 0.618)
        ("Phenomenon Investigators", LIMITED, "yours", 0.789),
        ("Phenomenon Investigators", BRAWL, "yours", 0.843),
        ("Phenomenon Investigators", COMMANDER, "yours", 0.883),
    ],
    ids=_id,
)
def test_c8_a_label_chosen_as_it_enters_removes_with_no_condition(
    name, board, side, hand
):
    value = impact(test_card(name), board, side)[0]
    assert value == pytest.approx(hand, abs=WITHIN)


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
# figures are the probe's (``probe-c9-after.txt``): uses x per use (the 0.70
# in it) = value. A range of 0.0005: the smallest move, Dutiful Replicator's on
# limited, is 0.0045.

C9_WITHIN = 0.0005


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # Aurora Shifter: "At the beginning of combat on your turn, you may pay
        # {E}{E}. When you do, this creature becomes a copy of another target
        # creature you control (...)": the copy waits on energy, a cost the board
        # does not price (a condition). Was 0.1738 / 0.1648 / 0.2251.
        # limited: 0.8713 x 0.1396 = 0.1217
        ("Aurora Shifter", LIMITED, 0.1217),
        # brawl: 0.9034 x 0.1277 = 0.1153
        ("Aurora Shifter", BRAWL, 0.1153),
        # commander: 0.9189 x 0.1715 = 0.1576
        ("Aurora Shifter", COMMANDER, 0.1576),
        # Dutiful Replicator: "When this creature enters, you may pay {1}. When
        # you do, create a token that's a copy of target token you control not
        # named Dutiful Replicator.": the copy waits on the {1}, which the record
        # reads as a condition for every link of the card (pricing mana given up
        # on resolution by supply is the ruling on costs' build, not yet made).
        # Was 0.0149 / 0.0205 / 0.0333.
        # limited: 0.8372 x 0.0125 = 0.0104
        ("Dutiful Replicator", LIMITED, 0.0104),
        # brawl: 0.8760 x 0.0164 = 0.0144
        ("Dutiful Replicator", BRAWL, 0.0144),
        # commander: 0.9013 x 0.0258 = 0.0233
        ("Dutiful Replicator", COMMANDER, 0.0233),
        # Elvish Hydromancer: "When this creature enters, if it was kicked, create
        # a token that's a copy of target creature you control.": the copy waits
        # on the kicker, the controller's own condition. Was 0.1810 / 0.1820 /
        # 0.2208.
        # limited: 0.8372 x 0.1514 = 0.1267
        ("Elvish Hydromancer", LIMITED, 0.1267),
        # brawl: 0.8760 x 0.1455 = 0.1274
        ("Elvish Hydromancer", BRAWL, 0.1274),
        # commander: 0.9013 x 0.1715 = 0.1546
        ("Elvish Hydromancer", COMMANDER, 0.1546),
        # Esix, Fractal Bloom: "The first time you would create one or more tokens
        # during each of your turns, you may instead choose a creature other than
        # Esix and create that many tokens that are copies of that creature.": the
        # replacement's own "the first time ... each of your turns". Was 0.1184 /
        # 0.1342 / 0.2025.
        # limited: 0.5937 x 0.1396 = 0.0829
        ("Esix, Fractal Bloom", LIMITED, 0.0829),
        # brawl: 0.7358 x 0.1277 = 0.0939
        ("Esix, Fractal Bloom", BRAWL, 0.0939),
        # commander: 0.8264 x 0.1715 = 0.1417
        ("Esix, Fractal Bloom", COMMANDER, 0.1417),
        # Felhide Spiritbinder: "Inspired — Whenever this creature becomes
        # untapped, you may pay {1}{R}. If you do, create a token that's a copy of
        # another target creature (...)": the copy waits on the {1}{R}, a
        # condition for every link of the card as the record reads it. Was 0.1573
        # / 0.1538 / 0.2163.
        # limited: 0.7885 x 0.1396 = 0.1101
        ("Felhide Spiritbinder", LIMITED, 0.1101),
        # brawl: 0.8433 x 0.1277 = 0.1077
        ("Felhide Spiritbinder", BRAWL, 0.1077),
        # commander: 0.8831 x 0.1715 = 0.1514
        ("Felhide Spiritbinder", COMMANDER, 0.1514),
        # Saheeli, Radiant Creator: "At the beginning of combat on your turn, you
        # may pay {E}{E}{E}. When you do, create a token that's a copy of target
        # permanent you control (...)": energy, a condition. Was 0.1573 / 0.1538 /
        # 0.2163.
        # limited: 0.7885 x 0.1396 = 0.1101
        ("Saheeli, Radiant Creator", LIMITED, 0.1101),
        # brawl: 0.8433 x 0.1277 = 0.1077
        ("Saheeli, Radiant Creator", BRAWL, 0.1077),
        # commander: 0.8831 x 0.1715 = 0.1514
        ("Saheeli, Radiant Creator", COMMANDER, 0.1514),
        # Shifting Woodland: "Delirium — {2}{G}{G}: This land becomes a copy of
        # target permanent card in your graveyard until end of turn. Activate only
        # if there are four or more card types among cards in your graveyard.": an
        # activation restriction on a state, a condition (the ruling of
        # 2026-12-04). Was 0.1720 / 0.1813 / 0.2182.
        # limited: 0.7955 x 0.1514 = 0.1204
        ("Shifting Woodland", LIMITED, 0.1204),
        # brawl: 0.8726 x 0.1455 = 0.1269
        ("Shifting Woodland", BRAWL, 0.1269),
        # commander: 0.8905 x 0.1715 = 0.1527
        ("Shifting Woodland", COMMANDER, 0.1527),
        # Sliver Queen Avatar: "Whenever you cast a non-Sliver creature spell,
        # exile that spell. If you do, create a token that's a copy of a random
        # non-Shapeshifter Sliver creature card (...)": the copy waits on the
        # exile of the spell, something given up the board does not price (legal
        # nowhere). Was 0.1402 / 0.1085 / 0.1580.
        # limited: 0.7955 x 0.1233 = 0.0981
        ("Sliver Queen Avatar", LIMITED, 0.0981),
        # brawl: 0.8726 x 0.0870 = 0.0759
        ("Sliver Queen Avatar", BRAWL, 0.0759),
        # commander: 0.8905 x 0.1242 = 0.1106
        ("Sliver Queen Avatar", COMMANDER, 0.1106),
        # Thousand-Faced Shadow: "When this creature enters from your hand, if
        # it's attacking, create a token that's a copy of another target attacking
        # creature.": the trigger's own "if it's attacking". Was 0.1241 / 0.1169 /
        # 0.1679.
        # limited: 0.9017 x 0.0964 = 0.0869
        ("Thousand-Faced Shadow", LIMITED, 0.0869),
        # brawl: 0.9287 x 0.0881 = 0.0818
        ("Thousand-Faced Shadow", BRAWL, 0.0818),
        # commander: 0.9384 x 0.1253 = 0.1175
        ("Thousand-Faced Shadow", COMMANDER, 0.1175),
    ],
    ids=_id,
)
def test_c9_the_legend_rules_link_reads_the_copys_terms(name, board, hand):
    value = impact(test_card(name), board, "yours")[0]
    assert value == pytest.approx(hand, abs=C9_WITHIN)
