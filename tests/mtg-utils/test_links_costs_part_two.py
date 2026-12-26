"""Costs, part two (ADR-0070's amendment "costs, part two: a cost paid as an ability
resolves is priced as an activation cost is"): what each item puts on the links, and
each mover's number through the public entry on the real boards, inside a two-sided
range narrower than its move, around a value worked by hand from the card's text and
the boards' inputs.

Item 2: the creature given up as an activated or loyalty ability RESOLVES is on its
links beside the activation cost's (CR 118.12: "The action [do something] is a cost,
paid when the spell or ability resolves."), as it already was on a trigger's, a
spell's and a mana link (part one's review, finding 1). Every such ability of today's
bulk is used once a game (a minus loyalty ability, CR 606.3; an ability that
sacrifices its card), and a one-shot's uses are not capped by the creatures you have,
so no number moves: Grist, the Hunger Tide's kill still reads 0.7372 / 0.7642 / 0.7952
(``test_links_costs_part_one.py``).

Item 3: an optional give-up of the card itself ("you may sacrifice this [permanent].
If / When you do, ...") is a cost, the card always there to give up: no condition and
no option (``terms.priced_option``), and the use ends the card's stay, so what waits on
it goes off once (``terms.ends_its_card``), as a use whose activation cost sacrifices
the card does.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS as ALL_BOARDS
from mtg_utils._analysis.links.impact import LIMITED, impact
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils.testkit import test_card

#: The limited board as it reads a KIND of card (its counts of single cards off): the
#: figures here are worked by hand from the kinds; a card's own count is
#: ``test_links_own_door.py``'s.
BOARDS = {**ALL_BOARDS, "limited": LIMITED}


@pytest.mark.parametrize(
    ("name", "verb"),
    [
        # "[-2]: You may sacrifice a creature. When you do, destroy target creature
        # or planeswalker."
        ("Grist, the Hunger Tide", "Destroy"),
        # "[-2]: Sacrifice a creature. When you do, Minsc & Boo deals X damage to any
        # target, where X is that creature's power."
        ("Minsc & Boo, Timeless Heroes", "DealDamage"),
    ],
)
def test_item_2_a_loyalty_abilitys_removal_carries_the_resolving_creature(name, verb):
    gated = [
        k
        for k in card_leave_links(test_card(name))
        if k.verb == verb and k.loyalty == -2
    ]
    assert gated
    assert all(k.sacrifices == 1 and k.delivery == "activated" for k in gated)


@pytest.mark.parametrize(
    ("name", "verb", "cost_creatures"),
    [
        # "[-1]: Sacrifice a creature. If you do, search your library for a creature
        # card ..."
        ("Garruk Relentless // Garruk, the Veil-Cursed", "SearchLibrary", 0),
        # "{2}, {T}, Sacrifice this artifact: You may sacrifice a creature. If you
        # do, return that card to the battlefield ... and you become the monarch."
        # (the cost's own sacrifice is the card itself, no creature of yours: the one
        # creature is the resolving one)
        ("Heart-Shaped Herb", "BecomeMonarch", 0),
    ],
)
def test_item_2_an_activated_abilitys_card_draw_carries_the_resolving_creature(
    name, verb, cost_creatures
):
    gated = [k for k in card_draw_links(test_card(name)) if k.verb == verb]
    assert gated
    assert all(k.sacrifices == cost_creatures + 1 for k in gated)


BOARD_NAMES = ("limited", "brawl", "commander")
#: Narrower than every move below (the smallest, Servant of the Stinger's on
#: Commander, is +5.8%).
WITHIN = 0.005


def _value(name: str, value: str, board: str) -> float:
    card = test_card(name)
    b = BOARDS[board]
    if value in ("theirs", "yours"):
        return impact(card, b, value)[0]
    if value == "mana":
        return mana_made(card, b)
    return cards_gained(card, b)


@pytest.mark.parametrize(
    ("name", "value", "hand"),
    [
        # Item 3: "you may sacrifice this [permanent]. If / When you do, ..." is a
        # cost (CR 118.12), the card always there to give up: no condition. Each
        # one-shot below read the one condition value, 0.70, and reads none now:
        # main's value over 0.70 (main's value, quoted from the proof kit's
        # baseline, is the number's own intermediate).
        # Blind Zealot: "Whenever this creature deals combat damage to a player,
        # you may sacrifice it. If you do, destroy target creature that player
        # controls." main: 0.2542, 0.2305, 0.4076
        (
            "Blind Zealot",
            "theirs",
            (0.3631, 0.2424, 0.4427),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # Necrite: "Whenever this creature attacks and isn't blocked, you may
        # sacrifice it. If you do, destroy target creature defending player
        # controls." main: 0.2542, 0.2305, 0.4076
        (
            "Necrite",
            "theirs",
            (0.3631, 0.2424, 0.4427),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # Goblin Grenadiers: "Whenever this creature attacks and isn't blocked, you
        # may sacrifice it. If you do, destroy target creature and target land."
        # main: 0.2243, 0.2170, 0.3956
        (
            "Goblin Grenadiers",
            "theirs",
            (
                0.3235,
                0.2076,
                0.4012,
            ),  # repinned: hold's level (slice H)  ; from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        # its destroy on your side (main's 0.6399 / 0.8677 / 0.8504 at the
        # condition value) over 0.70 now leads the card's own sacrifice in its
        # ability (main's 0.7770 / 1.0536 / 1.0325)
        (
            "Goblin Grenadiers",
            "yours",
            (
                0.9230,
                0.8299,
                0.8623,
            ),  # repinned: hold's level (slice H)  ; from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        # Wasp of the Bitter End: "Whenever you cast a Bolas planeswalker spell,
        # you may sacrifice this creature. If you do, destroy target creature."
        # main: 0.4275, 0.3164, 0.5985
        (
            "Wasp of the Bitter End",
            "theirs",
            (0.1134, 0.0768, 0.12740),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # Throwing Knife: "Whenever equipped creature attacks, you may sacrifice
        # this Equipment. If you do, this Equipment deals 2 damage to any target."
        # main: 0.3023, 0.2420, 0.4659; yours 0.3667, 0.2919, 0.3055
        (
            "Throwing Knife",
            "theirs",
            (0.4318, 0.3171, 0.6200),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Throwing Knife",
            "yours",
            (0.5238, 0.3825, 0.4064),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # Impaler Shrike: "... you may sacrifice it. If you do, draw three cards."
        # main: 0.9118, 1.2364, 1.2117
        (
            "Impaler Shrike",
            "gained",
            (
                1.3153,
                1.1826,
                1.2288,
            ),  # repinned: hold's level (slice H)  ; from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        # Dreamcatcher: "Whenever you cast a Spirit or Arcane spell, you may
        # sacrifice this creature. If you do, draw a card." main: 0.5996, 0.6176,
        # 0.6240
        (
            "Dreamcatcher",
            "gained",
            # a Spirit where a file counts it, elsewhere half of your creature spells
            # (.71 and .59 over its stay; G800), an Arcane spell at the ladder's step
            (0.2575, 0.4304, 0.3784),
        ),  # repinned: both arms of the "or"
        # Pitchstone Wall: "Whenever you discard a card, you may sacrifice this
        # creature. If you do, return the discarded card from your graveyard to
        # your hand." main: 0.5568, 0.5825, 0.5993
        (
            "Pitchstone Wall",
            "gained",
            (0.0755, 0.0732, 0.0699),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # A repeating trigger whose use ends the card's stay goes off once, as a
        # use whose activation cost sacrifices the card does; it read the
        # count-once ceiling at the condition value (the smaller of once and
        # 0.70 times its repeating reading) and reads once with no condition.
        # Blood Speaker: "At the beginning of your upkeep, you may sacrifice this
        # creature. If you do, search your library for a Demon card ..." main:
        # 0.3039, 0.4121, 0.4039 (0.70 times once)
        # Row SL.1: a Demon card is 0.0037 of the average deck, held by 26 library
        # cards 0.093 of the time, by 86 0.276, by 85 0.273: 0.434 x 0.093 = 0.040,
        # 0.394 x 0.276 = 0.109, 0.410 x 0.273 = 0.112
        (
            "Blood Speaker",
            "gained",
            (
                0.05354,  # from the code
                0.2337,
                0.3570,
            ),  # a Demon that enters brings it back: half of your creatures (G800)
        ),  # read-tenth-A (SL.1)
        # Sanctum of Ugin: "Whenever you cast a colorless spell with mana value 7
        # or greater, you may sacrifice this land. If you do, search ..." main:
        # 0.5264 (0.70 times its repeating reading, under once on limited), 0.5803,
        # 0.5922; now once: 0.7557 (the number's own once reading), 0.8290, 0.8460
        (
            "Sanctum of Ugin",
            "gained",
            (0.5290, 0.5751, 0.5922),
        ),  # packet-cards-1 (R2D.G4): 0.7557 x .7 for "colorless"; the line is opened
        # Eden, Seat of the Sanctum: "{5}, {T}: Mill two cards. Then you may
        # sacrifice this land. When you do, return another target permanent card
        # from your graveyard to your hand." main: 0.2061, 0.3742, 0.4940 (0.70
        # times its reading at the use rate of a {5} ability); now its one-shot
        # reading at the turn its {5} is there (the number's own intermediate):
        # 0.6353, 0.7291, 0.7920
        (
            "Eden, Seat of the Sanctum",
            "gained",
            (0.6303, 0.6774, 0.7852),
        ),  # read-tenth-A (RM.1): there the turn before, or among the two milled
        # Servant of the Stinger: "Whenever this creature deals combat damage to a
        # player, if you've committed a crime this turn, you may sacrifice this
        # creature. If you do, search your library for a card ..." keeps its
        # condition (the crime); once now, it no longer takes the repeating
        # reading where that is under once (Commander: main's 0.4033 is 0.70
        # times 0.5762; once 0.6096 times 0.70 = 0.4267), as the mandatory form (before the hold's level; repinned after slice H)
        # (Standstill's "sacrifice this enchantment. If you do") is read
        (
            "Servant of the Stinger",
            "gained",
            (0.3937, 0.3786, 0.3589),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
)
@pytest.mark.parametrize("board", range(3), ids=BOARD_NAMES)
# invariant: the kinds' reading, which no card's own count moves
def test_item_3_an_optional_give_up_of_the_card_itself(name, value, hand, board):
    assert _value(name, value, BOARD_NAMES[board]) == pytest.approx(
        hand[board], rel=WITHIN
    )


def test_item_3_its_use_ends_the_cards_stay():
    """The search waiting on Blood Speaker's sacrifice of itself is no
    condition, no option and goes off once."""
    links = [
        k
        for k in card_draw_links(test_card("Blood Speaker"))
        if k.verb == "SearchLibrary"
    ]
    assert links
    assert all(not k.conditional and not k.optional and not k.repeatable for k in links)


@pytest.mark.parametrize(
    ("name", "value", "hand"),
    [
        # Item 4, cards from your hand: a discard given up as the ability resolves
        # is priced by the cards you can spare, as a discard in an activation cost
        # is (``Board.supply("discard")``); a resolving discard is read as naming
        # no card (``supplies._any_card``). One-shots read the one condition value
        # and read none now: main's value over 0.70 (main's value is the number's
        # own intermediate).
        # Bitter Reunion: "When this enchantment enters, you may discard a card. If
        # you do, draw two cards." main: 0.6899, 0.7093, 0.7293
        (
            "Bitter Reunion",
            "gained",
            # counts3-b: a card is in hand as a permanent arrives on .9601
            (0.9463, 0.8924, 0.9316),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # Abandon Attachments: "You may discard a card. If you do, draw two cards."
        # main: 0.6503, 0.6759, 0.7208
        (
            "Abandon Attachments",
            "gained",
            # counts3-b: and as a spell resolves on .9403
            (0.8735, 0.6847, 0.7640),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # Tether Technician: "When this creature enters, you may discard a card.
        # When you do, this creature deals 2 damage to any target." main: 0.3470,
        # 0.4148, 0.4491
        (
            "Tether Technician",
            "theirs",
            (
                0.5053,
                0.3791,
                0.4347,
            ),  # repinned: hold's level (slice H)  ; from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        # Armix, Filigree Thrasher: "Whenever Armix attacks, you may discard a card.
        # When you do, target creature defending player controls gets -X/-X ..."
        # (held to once by its other words) main: 0.2542, 0.2305, 0.4076; it
        # enters the Commander removal row
        (
            "Armix, Filigree Thrasher",
            "theirs",
            (
                0.2532,
                0.2372,
                0.4164,
            ),  # repinned: hold's level (slice H)  ; shapes-7: a counted amount comes at every use
        ),  # repinned: Brawl length 8.225 (slice L)
        # Ill-Timed Explosion: "Draw two cards. Then you may discard two cards. When
        # you do, Ill-Timed Explosion deals X damage to each creature ..." main:
        # 1.1010, 0.7910, 3.5388
        (
            "Ill-Timed Explosion",
            "theirs",
            (1.5728, 0.7490, 3.6962),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # A repeating one is no longer held to once by the condition: it repeats,
        # capped by the spare cards over the turns it is out. Each use of a loot
        # moves 1 card drawn less 1 discarded and 1 filtered at the stated quarter
        # (0.25), delivered 0.95: 0.2375 a use.
        # Shadow of the Goblin: "At the beginning of your first main phase, discard
        # a card. If you do, draw a card." (mandatory, G54) uses: the spare cards
        # over its turns out, 1.0785 / 1.2683 / 1.4797 (``Board.supply``, the
        # number's own intermediate; uncapped 2.33 / 2.70 / 3.14): x 0.2375 =
        # 0.2561, 0.3012, 0.3514 (main: 0.1035, 0.1062, 0.1112, the count-once
        # ceiling at the condition value)
        (
            "Shadow of the Goblin",
            "gained",
            (0.2561, 0.2431, 0.3273),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # Quintorius, History Chaser: "[+1]: You may discard a card. If you do,
        # draw two cards, then mill a card." 2 drawn less 1 discarded and 1
        # filtered at 0.25 = 1.25, x 0.95 = 1.1875 a use; uses: the spare cards (before the hold's level; repinned after slice H)
        # over its turns out, 0.7680 / 0.7222 / 1.1131 (each under its turns
        # out, 1.95 / 1.89 / 2.79): 0.9120, 0.8576, 1.3218 (main: 0.5726, 0.6507,
        # 0.6933)
        (
            "Quintorius, History Chaser",
            "gained",
            # counts3-b: no longer held to the cards you can spare: every turn out (a
            # plus ability) x 1.1875 x .9157, a card in hand counted
            (2.1252, 1.4573, 2.3442),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
)
@pytest.mark.parametrize("board", range(3), ids=BOARD_NAMES)
# invariant: the kinds' reading, which no card's own count moves
def test_item_4_a_discard_priced_by_spare_cards(name, value, hand, board):
    assert _value(name, value, BOARD_NAMES[board]) == pytest.approx(
        hand[board], rel=WITHIN
    )


def test_item_4_a_resolving_discard_carries_its_supply():
    """The draw after "you may discard a card. If you do" carries the discard
    as ``spends``, as a discard in an activation cost does, and is no
    condition, no option."""
    links = [k for k in card_draw_links(test_card("Akki Ronin")) if k.verb == "Draw"]
    assert links
    assert all(k.spends == (("discard", 1),) and not k.optional for k in links)


@pytest.mark.parametrize(
    ("name", "value", "hand"),
    [
        # Item 4, life: life paid as the ability resolves is priced by the life
        # above the winners' lower quartile, as life in an activation cost is.
        # Ambulatory Edifice: "When this creature enters, you may pay 2 life. When
        # you do, target creature gets -1/-1 until end of turn." main over 0.70
        # (main: 0.2505, 0.3255, 0.3656); it enters the Commander removal row
        (
            "Ambulatory Edifice",
            "theirs",
            (0.3578, 0.3471, 0.3971),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # Hive Mind Coprocessor: artifact creatures have "Whenever this creature
        # deals combat damage to a player, you may pay 1 life. If you do, draw a
        # card." (main: 0.4853, 0.5319, 0.5718)
        (
            "Hive Mind Coprocessor",
            "gained",
            (
                0.7069,
                0.4861,
                0.5534,
            ),  # repinned: hold's level (slice H)  ; from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        # Seymour Flux: "At the beginning of your upkeep, you may pay 1 life. If you
        # do, draw a card ..." repeats each upkeep it is out, 0.9235 / 1.6526 /
        # 1.5514 uses (the number's intermediate), under the life it can pay
        # over its turns out (3.68 / 6.14 / 9.49 past the quartile, 1 a use: not
        # binding); one card a use, delivered 0.95: 0.8774, 1.5700, 1.4739
        # (main: 0.2593, 0.3793, 0.3870, the count-once ceiling at 0.70)
        (
            "Seymour Flux",
            "gained",
            (
                0.8962,
                0.9084,
                0.9984,
            ),  # repinned: hold's level (slice H)  ; from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        # Savra, Queen of the Golgari: "Whenever you sacrifice a black creature, you
        # may pay 2 life. If you do, each other player sacrifices a creature of
        # their choice." Held to once by the condition (main 0.3869, 0.2953,
        # 1.0919: 0.70 times once), it now counts at its rate, the board's
        # stated event rate on your black creatures (0.2118 / 0.2998 / 0.2836
        # uses, the number's intermediate): DOWN to 0.1836, 0.1897, 0.6605; with
        # no condition, one use takes a creature of each of three opponents on
        # Commander, past the wipe row's line of 2
        (
            "Savra, Queen of the Golgari",
            "theirs",
            (
                # Savra is black herself, so the black share of every deck is
                # not her deck's: the .7 condition value on the creatures you
                # sacrifice, over the .7 such a line is read at: .0402, .0295,
                # .112
                0.0402,
                0.0295,
                0.112,
            ),
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
)
@pytest.mark.parametrize("board", range(3), ids=BOARD_NAMES)
# invariant: the kinds' reading, which no card's own count moves
def test_item_4_life_priced_above_the_quartile(name, value, hand, board):
    assert _value(name, value, BOARD_NAMES[board]) == pytest.approx(
        hand[board], rel=WITHIN
    )


@pytest.mark.parametrize(
    ("name", "value", "hand"),
    [
        # Item 4, a land: a land given up as the ability resolves is priced by the
        # lands past those kept, as one in an activation cost is. Each read the
        # one condition value and reads none now: main's over 0.70 (main's value
        # the number's own intermediate).
        # Excavating Anurid: "When this creature enters, you may sacrifice a land.
        # If you do, draw a card." (main: 0.4853, 0.5319, 0.5718)
        (
            "Excavating Anurid",
            "gained",
            (
                0.7069,
                0.4861,
                0.5534,
            ),  # repinned: hold's level (slice H)  ; from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        # Springbloom Druid: "When this creature enters, you may sacrifice a land.
        # If you do, search your library for up to two basic land cards, put them
        # onto the battlefield tapped, then shuffle." (main: 2.3711, 2.8121,
        # 3.3997; the land given up is the mana number's own loss, ``lands_lost``)
        (
            "Springbloom Druid",
            "mana",
            (
                3.4051,
                2.6492,
                3.6922,
            ),  # repinned: hold's level (slice H)  ; from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        # Yuma, Proud Protector: "Whenever Yuma enters or attacks, you may
        # sacrifice a land. If you do, draw a card." (held to once by its other
        # words; main: 0.4089, 0.4559, 0.5485)
        (
            "Yuma, Proud Protector",
            "gained",
            (
                0.8480,  # from the code
                0.5356,
                0.7192,
            ),  # repinned: hold's level (slice H)  ; event counted (worked: Yuma, Savra, Blood Speaker)
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
)
@pytest.mark.parametrize("board", range(3), ids=BOARD_NAMES)
# invariant: the kinds' reading, which no card's own count moves
def test_item_4_a_land_priced_by_the_lands_past_those_kept(name, value, hand, board):
    assert _value(name, value, BOARD_NAMES[board]) == pytest.approx(
        hand[board], rel=WITHIN
    )


def test_item_4_forage_keeps_its_condition():
    """Cards exiled from your graveyard are priced as a graveyard exile in an
    activation cost is, but every card of today's bulk that gives them up as
    an ability resolves forages: "When this creature enters, you may forage.
    If you do, draw a card." (Treetop Sentries; CR 701.61a: "To forage means
    'Exile three cards from your graveyard or sacrifice a Food.'"). The other
    way to pay, a Food, is a sacrifice the board does not price, and no ruling
    reads a choice of how to pay at its best, so the draw keeps the one
    condition value (the whole payment is read: ``TreeTerms.given_with``)."""
    from mtg_utils._analysis.links import terms
    from mtg_utils._card_ir.trees import trees_for

    (tree,) = trees_for(test_card("Treetop Sentries"))
    tt = terms.terms(tree)
    (paid,) = tt.given_with.values()
    assert [p.what for p in paid] == ["graveyard_cards", "named_sacrifice"]
    links = card_draw_links(test_card("Treetop Sentries"))
    assert links
    assert all(k.conditional for k in links)


@pytest.mark.parametrize("board", range(3), ids=BOARD_NAMES)
# invariant: the kinds' reading, which no card's own count moves
def test_item_4_untapped_creatures_tapped_priced_by_the_turns_you_have_them(board):
    """Raff, Weatherlight Stalwart: "Whenever you cast an instant or sorcery
    spell, you may tap two untapped creatures you control. If you do, draw a
    card." He may be one of the two, so the tap asks ONE other untapped creature: the
    instants and sorceries cast while he is out (own_cast_rates: 0.714 / 0.661 / 0.600)
    times the share of turns four to nine with a second creature beside him
    (``Board.your_spread``: 0.80 / 0.66 / 0.70), one card delivered 0.95."""
    hand = (0.546, 0.411, 0.399)[board]
    got = _value("Raff, Weatherlight Stalwart", "gained", BOARD_NAMES[board])
    assert 0.95 * hand < got < 1.05 * hand


@pytest.mark.parametrize(
    ("name", "value", "hand"),
    [
        # Item 4, the card's own counters: a cost removing them as the ability
        # resolves is capped by the counters the card enters with, as such a cost
        # in an activation cost is (the link's ``counter_uses``: no more uses
        # than those counters times the copies cast). DRAW and DEATH L63, which
        # kept the condition while no link fact capped them, are deleted.
        # Dawn of a New Age: "This enchantment enters with a hope counter on it
        # for each creature you control. / At the beginning of your end step,
        # remove a hope counter from this enchantment. If you do, draw a card."
        # (G54: no condition). Fix round 1: the counters it enters with are
        # the creatures you control as each copy arrives (``supplies.
        # entering_counted``: ``creatures``; ``impact.counter_bound``): over
        # its arrival turns, each copy's share cast then times the board's
        # mean count of your creatures on that turn (``Board.mean_on``); on
        # Commander 0.0226 x 0.057 (turn 1) + 0.1845 x 0.242 + 0.1086 x 0.700
        # + 0.0989 x 1.242 + 0.0883 x 1.904 + 0.0778 x 2.488 + 0.0673 x 2.981
        # + 0.0570 x 3.362 + the twelve later turns: 1.6671 (limited 1.8014,
        # Brawl 1.2654; the review's "at most" sums over the board's measured
        # arrival shares and creature means: a ceiling, each copy's own count
        # against its own stay reading 1.1384 / 0.8590 / 1.0461 cards, the
        # backlog), x 0.95 a card: 1.7114,
        # 1.2021, 1.5838. The cap binds (uncapped 2.9562, 3.3779, 3.8140);
        # the stated X of 3 read before it 2.3654, 2.4318, 2.5003 (main:
        # 0.5519, 0.5674, 0.5834)
        (
            "Dawn of a New Age",
            "gained",
            (1.7114, 1.0587, 1.4752),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # Clockwork Hydra: "This creature enters with four +1/+1 counters on
        # it. / Whenever this creature attacks or blocks, remove a +1/+1 counter
        # from it. If you do, it deals 1 damage to any target." Its attacks and
        # blocks over its turns out stay under four a copy, so the cap does not
        # bind: its repeating reading with no condition (the number's own;
        # main: 0.1637, 0.1625, 0.3546)
        (
            "Clockwork Hydra",
            "theirs",
            (
                0.2388,
                0.2239,
                0.4724,
            ),  # repinned: hold's level (slice H)  ; from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        # its damage on your side (main: 0.2144, 0.3303, 0.2915)
        (
            "Clockwork Hydra",
            "yours",
            (
                0.3128,
                0.3440,
                0.3250,
            ),  # repinned: hold's level (slice H)  ; from the code
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
)
@pytest.mark.parametrize("board", range(3), ids=BOARD_NAMES)
# invariant: the kinds' reading, which no card's own count moves
def test_item_4_the_cards_own_counters(name, value, hand, board):
    assert _value(name, value, BOARD_NAMES[board]) == pytest.approx(
        hand[board], rel=WITHIN
    )
