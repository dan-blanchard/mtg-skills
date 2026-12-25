"""Costs, part one (ADR-0070's amendment "costs, part one: what a card makes its
controller give up on resolution"): each mover's number through the public entry
on the real boards, inside a two-sided range narrower than its move, around a value
worked by hand from the card's text and the boards' inputs.

Item 2: a plain creature given up at the controller's own option is a cost priced by
the creatures you have on ANY unit, not only a repeating trigger (the owner's rulings
on costs, "whether the ability is one-shot or repeating", and on an optional creature
cost; CR 118.12: "The action [do something] is a cost, paid when the spell or ability
resolves."). Each one-shot mover below read the one condition value, 0.70, and reads
none now: its value is main's over 0.70 (main's value, quoted from the proof kit's
baseline, is the number's own intermediate; the 0.70 is ``Board.conditional``). The
loyalty-ability movers (Grist's kill, a minus, counted once a game) read the same.
Thomil, the Destroyer's repeating [0] and Cavalier of Night are worked in full in
``test_links_count_once_ceiling.py``.
"""

from __future__ import annotations

import pytest
from test_links_count_once_ceiling import to_give

from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.impact import BOARDS as ALL_BOARDS
from mtg_utils._analysis.links.impact import LIMITED, cast_turns, impact
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils.testkit import test_card

#: The limited board as it reads a KIND of card (its counts of single cards off): the
#: figures here are worked by hand from the kinds; a card's own count is
#: ``test_links_own_door.py``'s.
BOARDS = {**ALL_BOARDS, "limited": LIMITED}

BOARD_NAMES = ("limited", "brawl", "commander")
#: Narrower than every move here (each is 1/0.70, +43%).
WITHIN = 0.005


#: Who asks for the creature as its trigger resolves: its mana value and whether it is
#: a creature itself, which asks for another. The rest ask as an ability resolves
#: (Grist's, Heart-Shaped Herb's), whose player picks the turn.
ASKS = {
    "Ruthless Lawbringer": (3, True),
    "Killmonger, Scourge of Wakanda": (4, True),
    "Skyfisher Spider": (4, True),
    "Cavalier of Night": (5, True),
    "Kardur's Vicious Return": (4, False),
    "Heart-Piercer Manticore": (4, True),
    "Bolg of the North": (5, True),
    "Unscrupulous Contractor": (3, True),
    "Lord Skitter's Butcher": (3, True),
    "Disciple of Freyalise // Garden of Freyalise": (6, True),
    "The Huntsman's Redemption": (3, False),
    "Undercity Scavenger": (4, True),
    "Ruthless Technomancer": (4, True),
}


def _there(name: str, board: str) -> float:
    """By hand, the share of the turns it is asked on that a creature is there to give:
    the turns the card is cast; a Saga's second chapter's, a turn later."""
    if name not in ASKS:
        return 1.0
    mana_value, creature = ASKS[name]
    b = BOARDS[board]
    if name == "The Huntsman's Redemption":
        # in the games that reach that turn
        uses = tuple(
            (t + 1, n * b.reaches[t + 1] / b.reaches[t])
            for t, n in cast_turns(mana_value, b, "other")
            if t + 1 < len(b.reaches)
        )
    else:
        uses = cast_turns(mana_value, b, "creature" if creature else "other")
    return to_give(uses, b, beside=creature) / sum(n for _t, n in uses)


def _value(name: str, value: str, board: str) -> float:
    card = test_card(name)
    b = BOARDS[board]
    if value == "theirs":
        return impact(card, b, "theirs")[0]
    if value == "yours":
        return impact(card, b, "yours")[0]
    if value == "gained":
        return cards_gained(card, b)
    return mana_made(card, b)


@pytest.mark.parametrize(
    ("name", "value", "hand"),
    [
        # Ruthless Lawbringer: "When this creature enters, you may sacrifice another
        # creature. When you do, destroy target nonland permanent."
        # main: 0.5362, 0.5611, 0.5773; over 0.70: 0.7661, 0.8015, 0.8247
        (
            "Ruthless Lawbringer",
            "theirs",
            (0.7661, 0.5983, 0.6269),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # Killmonger, Scourge of Wakanda: "When Killmonger enters, you may sacrifice
        # another creature. When you do, destroy target nonland permanent an opponent
        # controls." main: 0.5051, 0.5401, 0.5656
        (
            "Killmonger, Scourge of Wakanda",
            "theirs",
            (
                0.7277,
                0.5294,
                0.5736,
            ),  # repinned: hold's level (slice H)  # from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        # Skyfisher Spider: "When this creature enters, you may sacrifice another
        # creature. When you do, destroy target nonland permanent."
        # main: 0.5051, 0.5401, 0.5656
        (
            "Skyfisher Spider",
            "theirs",
            (
                0.7277,
                0.5294,
                0.5736,
            ),  # repinned: hold's level (slice H)  # from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        # Grist, the Hunger Tide: "[-2]: You may sacrifice a creature. When you do,
        # destroy target creature or planeswalker." main: 0.5160, 0.5349, 0.5567
        (
            "Grist, the Hunger Tide",
            "theirs",
            (0.8330, 0.6949, 0.7419),  # repinned: a minus 1.13 uses (decision 212)
        ),  # repinned: Brawl length 8.225 (slice L)
        # Grist on your side: the destroy can take your own creature; per ability the
        # best of its links (the sacrifice itself, unchanged: 0.6564 / 0.5846 /
        # 0.6291 on main, and the destroy, main's 0.5640 / 0.5846 / 0.6084 over
        # 0.70): 0.8057, 0.8352, 0.8691 (9.115 turns; repinned after slice L)
        (
            "Grist, the Hunger Tide",
            "yours",
            (0.9104, 0.7594, 0.8108),  # repinned: a minus 1.13 uses (decision 212)
        ),  # repinned: Brawl length 8.225 (slice L)
        # Cavalier of Night: "When this creature enters, you may sacrifice another
        # creature. When you do, destroy target creature an opponent controls."
        # main: 0.4675, 0.5123, 0.5507
        (
            "Cavalier of Night",
            "theirs",
            (
                0.6808,
                0.4682,
                0.5330,
            ),  # repinned: hold's level (slice H)  # from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        # Kardur's Vicious Return: "I — You may sacrifice a creature. When you do,
        # this Saga deals 3 damage to any target." main: 0.4015, 0.4488, 0.4909
        (
            "Kardur's Vicious Return",
            "theirs",
            (0.5736, 0.4745, 0.5426),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # its 3 damage on your side, main's 0.4462 / 0.4929 / 0.4887 over 0.70, now
        # above the sacrifice (0.5612 on limited, 0.6037 on Commander):
        # 0.6374, 0.7041, 0.6981
        (
            "Kardur's Vicious Return",
            "yours",
            (0.6374, 0.5211, 0.5401),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # Heart-Piercer Manticore: "When this creature enters, you may sacrifice
        # another creature. When you do, this creature deals damage equal to that
        # creature's power to any target." main: 0.3967, 0.4482, 0.4779
        (
            "Heart-Piercer Manticore",
            "theirs",
            (
                0.5716,
                0.4393,
                0.4847,
            ),  # repinned: hold's level (slice H)  # from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        # Bolg of the North: "When Bolg enters, you may sacrifice another creature.
        # When you do, Bolg deals damage equal to that creature's power to another
        # target creature." main: 0.3672, 0.4251, 0.4654
        (
            "Bolg of the North",
            "theirs",
            (
                0.5348,
                0.3885,
                0.4504,
            ),  # repinned: hold's level (slice H)  # from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        # Unscrupulous Contractor: "When this creature enters, you may sacrifice a
        # creature. When you do, target player draws two cards and loses 2 life."
        # main: 1.1135, 1.1651, 1.1987
        (
            "Unscrupulous Contractor",
            "gained",
            (1.5907, 1.2423, 1.3018),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # Lord Skitter's Butcher: "When this creature enters, choose one — … • You
        # may sacrifice another creature. If you do, scry 2, then draw a card."
        # main: 0.8351, 0.8738, 0.8990
        (
            "Lord Skitter's Butcher",
            "gained",
            (1.1931, 0.9317, 0.9763),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # Heart-Shaped Herb: "{2}, {T}, Sacrifice this artifact: You may sacrifice a
        # creature. If you do, return that card to the battlefield under its owner's
        # control with three +1/+1 counters on it and you become the monarch."
        # main: 0.4581, 0.5205, 0.5546
        (
            "Heart-Shaped Herb",
            "gained",
            (0.6544, 0.5503, 0.6130),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # Disciple of Freyalise: "When this creature enters, you may sacrifice
        # another creature. If you do, you gain X life and draw X cards, where X is
        # that creature's power." main: 0.3948, 0.4893, 0.5496
        (
            "Disciple of Freyalise // Garden of Freyalise",
            "gained",
            (
                1.2760,  # shapes-7: a counted amount comes at every use  # from the code
                0.8965,  # shapes-7: a counted amount comes at every use
                1.0985,  # shapes-7: a counted amount comes at every use
            ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ),
        # The Huntsman's Redemption: "II — You may sacrifice a creature. If you do,
        # search your library for a creature or basic land card, reveal it, put it
        # into your hand, then shuffle." main: 0.4692, 0.4979, 0.5318
        (
            "The Huntsman's Redemption",
            "gained",
            (0.6703, 0.5635, 0.6273),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # Undercity Scavenger: "When this creature enters, you may sacrifice another
        # creature. If you do, put two +1/+1 counters on this creature, then scry 2."
        # main: 0.2622, 0.2804, 0.2936
        (
            "Undercity Scavenger",
            "gained",
            (
                0.3778,
                0.2748,
                0.2978,
            ),  # repinned: hold's level (slice H)  # from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        # Crypt Lurker: "When this creature enters, you may sacrifice a creature or
        # discard a creature card. If you do, draw a card." One price, paid once: a card
        # in hand before a creature, given up only with no card in hand (0.053 / 0.039 /
        # 0.055 of the turns it is cast): 0.749 / 0.550 / 0.596 draws delivered x (0.25
        # where a card went for it, 1 where a creature did)
        ("Crypt Lurker", "gained", (0.2186, 0.1535, 0.1735)),  # from the code
        # Ruthless Technomancer: "When this creature enters, you may sacrifice
        # another creature you control. If you do, create a number of Treasure
        # tokens equal to that creature's power." main: 0.5520, 0.5903, 0.6182
        (
            "Ruthless Technomancer",
            "mana",
            (
                0.7953,
                0.5785,
                0.6269,
            ),  # repinned: hold's level (slice H)  # from the code
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
)
@pytest.mark.parametrize("board", range(3), ids=BOARD_NAMES)
# invariant: the kinds' reading, which no card's own count moves
def test_item_2_an_optional_creature_cost_on_any_unit(name, value, hand, board):
    """Each value of a use, on the turns a creature is there to give (:func:`_there`)."""
    there = _there(name, BOARD_NAMES[board])
    assert _value(name, value, BOARD_NAMES[board]) == pytest.approx(
        hand[board] * there, rel=WITHIN
    )


# Item 3: a mandatory "Do X. If you do, Y" is a cost priced by its supply (the
# owner's ruling of 2026-12-04; CR 118.12): the card itself is always payable, a
# plain creature, a land of a basic land type, the card's own counters it enters
# with and mana are supplies the board measures, so the "if you do" is no
# condition. Each mover read the one condition value on the link it gates: main's
# value over 0.70 (main's, quoted from the proof kit, the number's intermediate).
@pytest.mark.parametrize(
    ("name", "value", "hand"),
    [
        # Mystery Key: "When equipped creature deals combat damage to a player,
        # sacrifice this Equipment. If you do, draw three cards."
        # main: 1.6558, 1.7023, 1.7502
        (
            "Mystery Key",
            "gained",
            (2.3654, 2.231, 2.329),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # Standstill: "When a player casts a spell, sacrifice this enchantment. If
        # you do, each of that player's opponents draws three cards."
        # main: 1.6558, 1.7023, 1.7502
        (
            "Standstill",
            "gained",
            # Commander: any of four players' first spell after it, .997 of the copies
            # out, never more than its three cards: .816 x .997 x 3 x .95
            # Brawl: a turn with both players' spells counted once (2.1885 added)
            (2.2062, 2.1770, 2.3202),
        ),
        # Garruk, the Veil-Cursed: "[-1]: Sacrifice a creature. If you do, search
        # your library for a creature card, reveal it, put it into your hand,
        # then shuffle." main: 0.6490, 0.6450, 0.6643
        (
            "Garruk Relentless // Garruk, the Veil-Cursed",
            "gained",
            (1.0477, 1.0033, 1.0724),  # repinned: a minus 1.13 uses (decision 212)
        ),
        # Aang's Iceberg: "Waterbend {3}: Sacrifice this enchantment. If you do,
        # scry 2." main: 0.2679, 0.2777, 0.2890
        (
            "Aang's Iceberg",
            "gained",
            # by hand .742 (Brawl .614) uses a seen copy, about .475 cards a use
            (0.3526, 0.2914, 0.3190),  # repinned: its price at once
        ),  # repinned: Brawl length 8.225 (slice L)
        # Flame-Kin War Scout: "When another creature enters, sacrifice this
        # creature. If you do, this creature deals 4 damage to that creature."
        # main: 0.3776, 0.2740, 0.5564
        (
            "Flame-Kin War Scout",
            "theirs",
            # Commander: the first creature of three opponents, .65 a turn of each
            (
                0.4442,
                0.2397,
                0.5555,
            ),  # repinned: hold's level (slice H)  ; from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        # The First Eruption: "I — This Saga deals 1 damage to each creature
        # without flying. ... III — Sacrifice a Mountain. If you do, this Saga
        # deals 3 damage to each creature." The two chapters add up; only III
        # moves: main 0.9668, 0.9318, 2.5551, of which III (the move over
        # 0.30/0.70) 0.5416, 0.4923, 1.5505 and I 0.4252, 0.4395, 1.0046;
        # III over 0.70: 0.7737, 0.7033, 2.2150; added to I:
        (
            "The First Eruption",
            "theirs",
            (1.1989, 0.8852, 2.6582),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
)
@pytest.mark.parametrize("board", range(3), ids=BOARD_NAMES)
# invariant: the kinds' reading, which no card's own count moves
def test_item_3_a_mandatory_cost_priced_by_its_supply(name, value, hand, board):
    assert _value(name, value, BOARD_NAMES[board]) == pytest.approx(
        hand[board], rel=WITHIN
    )


def _wait(name: str, verb: str):
    from mtg_utils._analysis.links import terms as tm
    from mtg_utils._card_ir.crosswalk.reads import tag_of
    from mtg_utils._card_ir.trees import trees_for

    for tree in trees_for(test_card(name)):
        tt = tm.terms(tree)
        nodes = {tt._index[id(n)]: n for n in tt._nodes if id(n) in tt._index}
        for key, rec in tt.items():
            if rec.after is not None and tag_of(nodes.get(key)) == verb:
                return rec.after
    raise AssertionError(name)


def test_item_3_the_record_errors_another_players_choice():
    """The two record errors the ruling names, and their kin. "Counter target
    spell unless its controller pays {2}. If they do, you create a Lander
    token." (Divert Disaster; CR 118.12a: "[Do something] unless [a player does
    something else]" means "[A player may do something else]. If [that player
    doesn't], [do something]."): the "If they do" waits on the payer's option,
    no mandatory instruction. "Target player discards a card unless they put a
    card from their hand on top of their library. If that player discards a
    card this way" (Tainted Specter): an instruction phase could not parse, a
    wait the record cannot read. Recover's "you may pay {2}{U}{U}. If you do,
    return this card ... Otherwise, exile this card." (Controvert): the
    controller's own payment. "that player discards a card at random. If the
    player does, they draw a card." (Skullknocker Ogre): the damaged player's
    discard, no payment of yours."""
    divert = _wait("Divert Disaster", "Token")
    assert (divert.waits_on, divert.decider) == ("free_option", "target_controller")
    assert _wait("Tainted Specter", "DamageAll").waits_on == "unknown"
    controvert = _wait("Controvert", "ChangeZone")
    assert (controvert.waits_on, controvert.decider, controvert.what) == (
        "payment",
        "you",
        ("mana",),
    )
    ogre = _wait("Skullknocker Ogre", "Draw")
    assert ogre.what == ()


# Item 4: the same costs under "when you do". DEATH L4x read an optional action
# that gives up what the board does not price as holding whenever the ability
# resolves; it is a cost read at the one condition value (the owner's ruling on
# costs): main's value times 0.70 (main's, quoted from the proof kit).
@pytest.mark.parametrize(
    ("name", "value", "hand"),
    [
        # Ambergris, Agent of Tyranny: "Whenever Ambergris, Agent of Tyranny
        # attacks, you may discard your hand and draw two cards. When you do,
        # target creature an opponent controls gets -X/-X until end of turn,
        # where X is the number of cards you've discarded this turn."
        # main: 0.5528, 0.4219, 0.8217
        (
            "Ambergris, Agent of Tyranny",
            "theirs",
            (
                0.2328,  # from the code
                0.1985,
                0.3837,
            ),  # repinned: hold's level (slice H)  ; shapes-7: a counted amount comes at every use
        ),  # repinned: Brawl length 8.225 (slice L)
        # Gilded Ambusher: "Whenever Gilded Ambusher attacks, you may sacrifice
        # another nonland permanent. When you do, each opponent exiles a
        # nonland, nontoken permanent they control ..." main: 0.3342, 0.2853,
        # 0.5510
        (
            "Gilded Ambusher",
            "theirs",
            (
                0.1473,
                0.1366,
                0.2478,
            ),  # repinned: hold's level (slice H)  ; shapes-7: a counted amount comes at every use
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
)
@pytest.mark.parametrize("board", range(3), ids=BOARD_NAMES)
# invariant: the kinds' reading, which no card's own count moves
def test_item_4_an_option_the_board_cannot_price(name, value, hand, board):
    assert _value(name, value, BOARD_NAMES[board]) == pytest.approx(
        hand[board], rel=WITHIN
    )


def test_item_4_a_mandatory_creature_before_when_you_do_is_carried():
    """ "Sacrifice a creature. When you do, all creatures get -X/-X until end of
    turn, where X is the sacrificed creature's toughness." (Tip the Scales):
    no condition (a "when you do" after a mandatory instruction), and the
    creature is on the link (``sacrifices``), as an activation cost's; a
    one-shot is not capped, so no number moves."""
    from mtg_utils._analysis.links.deaths import card_leave_links

    links = [
        k for k in card_leave_links(test_card("Tip the Scales")) if k.verb == "PumpAll"
    ]
    assert links
    assert all(k.sacrifices == 1 and not k.conditional for k in links)


@pytest.mark.parametrize(
    ("name", "uses", "a_use"),
    [
        # "When this creature enters, you may sacrifice another creature. If you do, put
        # two +1/+1 counters on this creature": a four-mana creature's casts x the 0.775
        # of those turns another creature is there
        ("Undercity Scavenger", 0.7949 * 0.775, 2),  # from the code
        # "At the beginning of your upkeep, you may sacrifice another creature. If you do,
        # put a +1/+1 counter on this creature": 1.1731 upkeeps x 0.837
        ("Redcap Gutter-Dweller", 1.1854 * 0.837, 1),  # from the code
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_what_if_you_do_buys_and_its_creature_are_counted_alike(name, uses, a_use):
    """The creature given up IS the "if you do": no condition value beside its counted
    chance, on what it buys as on what it costs."""
    rows = {
        (row.family, figure.unit): figure.value
        for row in card_readout(test_card(name), BOARDS["limited"]).families
        for figure in row.figures
    }
    assert rows["removal", "creatures removed"] == pytest.approx(uses, rel=WITHIN)
    placed = uses * a_use * 0.95
    assert rows["boosts", "counters placed"] == pytest.approx(placed, rel=WITHIN)


# invariant: the kinds' reading, which no card's own count moves
def test_a_line_at_the_one_condition_value_keeps_it_alone():
    """Tiger-Tribe Hunter: "Whenever this creature attacks, if you attacked with creatures
    with total power 6 or greater this combat, you may sacrifice another creature. When
    you do ...": its attacks (0.388) with one attacker or more beside it, to bring the
    2 power left (0.55 by the power of whole attacks, 0.68 by the number of attackers,
    which is the reading: HIGH where the other has 1), its damage a creature's power
    (0.5506 of them die to it), and no chance of another creature on top of it."""
    theirs = impact(test_card("Tiger-Tribe Hunter"), BOARDS["limited"], "theirs")[0]
    assert 0.55 * 0.388 * 0.5506 < theirs < 0.7 * 0.388 * 0.5506
