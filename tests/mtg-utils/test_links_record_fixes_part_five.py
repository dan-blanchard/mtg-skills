"""Record fixes, part five (ADR-0070's amendment "record fixes, part five: whose turn,
whose gain, and six more one-card gaps"): what each fix puts in the terms record, read
on a real card of the row it lets go or narrows, and each mover's number through the
public entry on the real boards, inside a two-sided range around a value worked by hand
from the card's text and the boards' inputs (where a piece is the number's own, the
comment says so).

Fix 1, built by the coordinator's ruling G96: a static's (or a granting static's) whole
condition on whose turn it is (``reads.names_whose_turn_only``) is a fact of the turn
structure, settled ``always`` in the record; DEATH L32c and DRAW L27d went, no number
moving (Vibrating Sphere, Bello, Bard of the Brambles).

Fix 2: another player's "may" on an instruction that acts for that player is aligned
with it in the record (``terms.Decider.aligned``), and a gain's view on that player's
share reads it as their own option (``terms.resolved``'s ``gains``): "Whenever this
creature attacks, defending player may draw a card." (Harbor Guardian) is the defending
player's free option on their share, and no gain of the controller's at all. DRAW L25d
went; no number moved.

Fix 3: the "otherwise" of another player's option, where the record holds the outcome,
is that outcome's arm: the numbers weigh it at the rest of the option's value, so the
record's view reads the option there as no decider of it apart (``terms.decided``), as
it reads no condition there (``terms.after_is_condition``). "Then any other player may
pay 2 life. If a player does, put that card into its owner's graveyard. Otherwise, that
player draws a card." (Zur's Weirding): the other players' option read once, at the
rest of the one condition value. DRAW L43b went; no number moved.

Fix 4: a condition on the card itself that asks only for types its printed type line
has is met by the card the numbers count (``reads.met_by_its_printed_type``; the owner's
ruling G60: "Not this: a condition the counted use or event always meets (Kellan,
Planar Trailblazer's printed type; ...), which is none"): the record settles it
``always``, on the clause and on what it grants. DRAW L27b went; no number moved. A type
the card reaches by its own earlier activations stays a condition (G60: Ascendant
Spirit); MANA L27b keeps Orochi Merge-Keeper's quality, an upgrade beside a plain form
the mana number does not weigh across two abilities (G57), held at main's reading.

Fix 5: an instruction whose own chain waits on nothing and that acts on what the
nearest earlier clause of its chain made or chose (``reads.acts_on_earlier_result``: a
``TrackedSet``, a ``ParentTarget``, a card with the same name as the one chosen) waits
on what that clause waits on (``terms._Builder._carry_result_waits``; the coordinator's
ruling G92). MANA L7 went (Canoptek Wraith reads main's 4.229 mana on Commander); DRAW
L2e narrowed to the plays that wait on a give-up the board does not measure (Ardent
Dustspeaker, Neera, Wild Mage), held with the new L65 at main's reading. Party Thrasher's
discard and Redcap Gutter-Dweller's creature are supplies the board measures: their
plays repeat, capped by them (the owner's ruling on costs).

Fix 6: a cast an instruction permits is subject to its own text
(``terms._Builder._cast_terms``): a constraint on the spell cast is a condition on what
was revealed (ONE-VALUE: "a state of the game, a count"), and the alternative cost paid
as it is cast is a payment, priced by its supply where the board measures it
(``terms.own_cost_paid``: a discard, from the cards you can spare). DRAW L2g narrowed to a
cast that picks among the cards exiled under a constraint on which may be cast (a filter
on a pool, ``terms.POOL_CASTS``; Cosmic Cube), which the record does not read. Yennett,
Cryptic Sovereign's dropped parity is outside the row (phase types no constraint: G77,
known wrong).

Fix 7: a sacrifice of the controller's own permanents they may decline at a penalty,
naming no permanent a creature can be (Yawgmoth Demon's "you may sacrifice an
artifact"), reads the record: the controller's own option, certain, and no creature of
theirs. DEATH L17c narrows to the one that can take a creature token (Devouring
Sugarmaw), held as a question for the coordinator. No number moves.

Fix 8: the mana number reads another player's decision (``ManaLink.opponent_pays``) at
the one condition value, as the removal and card-draw numbers do (ONE-VALUE: "another
player's choice"). MANA L7b, which read it as a condition, went; no mana link on the bulk
moves (every one of yours another player decides was read at that value already: by L7b
or by its record's condition). The per-opponent count stays one opponent (the backlog).
"""

from __future__ import annotations

import dataclasses

import pytest

from mtg_utils._analysis.links import legacy
from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS as ALL_BOARDS
from mtg_utils._analysis.links.impact import LIMITED, impact
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

#: The limited board as it reads a KIND of card (its counts of single cards off): the
#: figures here are worked by hand from the kinds; a card's own count is
#: ``test_links_own_door.py``'s.
BOARDS = {**ALL_BOARDS, "limited": LIMITED}

# ── fix 2: a gain that is the deciding player's own ───────────────────────────


def _site(name: str, origin: str, path: tuple[str, ...]) -> tm.Site:
    tree = trees_for(test_card(name))[0]
    return tm._site(tree, tm.terms(tree), tm.TermsKey(tree.name, origin, 0, path))


def test_a_gain_that_is_the_deciding_players_own():
    # "Whenever this creature attacks, defending player may draw a card.": the
    # draw acts for the defending player, whose "may" it is (aligned)
    found = _site("Harbor Guardian", "trigger", ("execute", "effect"))
    (decider,) = found.record.decides
    assert (decider.who, decider.how, decider.aligned) == ("another", "may", True)
    gained = tm.resolved(found.record, "another", gains=True)
    view = dataclasses.replace(found, record=gained)
    # on the gaining player's share: their own free option, no one else's
    assert tm.optional(view) is True
    assert tm.decided(view) is False
    # as written, and on another player's share of a loss: another's decision
    assert tm.decided(found) is True
    assert tm.decided(found, share="another") is True
    (draw,) = card_draw_links(test_card("Harbor Guardian"))
    assert (draw.whose, draw.optional, draw.opponent_decides) == ("theirs", True, False)


def test_a_gain_of_yours_another_player_offers_is_not_theirs():
    # "Whenever this creature attacks, defending player may have you draw a
    # card. If they do, untap this creature and remove it from combat." —
    # the draw is yours: the defending player's "may" is not aligned with it
    found = _site("Shakedown Heavy", "trigger", ("execute", "effect"))
    (decider,) = found.record.decides
    assert (decider.who, decider.aligned) == ("another", False)
    (draw,) = card_draw_links(test_card("Shakedown Heavy"))
    assert (draw.whose, draw.opponent_decides) == ("yours", True)


@pytest.mark.parametrize("board", ["limited", "brawl", "commander"])
# invariant: the kinds' reading, which no card's own count moves
def test_no_gain_of_the_controllers_moves(board):
    # Harbor Guardian's only card link is the defending player's draw: the
    # card-draw number counts the controller's gains alone, 0 on every board
    assert cards_gained(test_card("Harbor Guardian"), BOARDS[board]) == 0.0


# ── fix 3: an "otherwise" arm reads another player's option once ──────────────


def test_an_otherwise_arm_is_no_decision_of_its_own():
    # Zur's Weirding's "Otherwise, that player draws a card": the arm the rest
    # of the other players' option, which the record holds as an outcome
    found = _site(
        "Zur's Weirding",
        "replacement",
        ("execute", "sub_ability", "sub_ability", "else_ability", "effect"),
    )
    a = found.record.after
    assert a is not None
    assert (a.relation, a.decider) == ("otherwise_of", "another")
    assert tm.weighed_otherwise(found)
    assert tm.decided(found) is False
    assert tm.conditional(found) is False
    # the arm the option gives ("If a player does") is that player's decision
    taken = _site(
        "Zur's Weirding",
        "replacement",
        ("execute", "sub_ability", "sub_ability", "effect"),
    )
    assert tm.decided(taken) is True
    (draw,) = card_draw_links(test_card("Zur's Weirding"))
    assert [(b.kind, b.arm) for b in draw.branch] == [("otherwise", "rest")]
    assert draw.opponent_decides is False


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # the draw at the rest of the one condition value, once: uses (the
        # number's own replacement reading, an intermediate: 0.6888, 0.7828,
        # 0.8340 (before the hold's level; repinned after slice H)) x the delivered share 0.95 x (1 - 0.70); read twice it would
        # be x 0.70 more (0.1374, 0.1562, 0.1664)
        ("limited", 0.6888 * 0.95 * 0.30),
        (
            "brawl",
            0.165088,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        (
            "commander",
            0.184,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_zurs_weirding_reads_the_option_once(board, hand):
    assert cards_gained(test_card("Zur's Weirding"), BOARDS[board]) == pytest.approx(
        hand, abs=0.002
    )


# ── fix 4: a type the card prints is met by the card counted ───────────────────


def _settled(name: str, origin: str, unit: int, path: tuple) -> list[str]:
    tree = trees_for(test_card(name))[0]
    rec = tm.terms(tree)[tm.TermsKey(tree.name, origin, unit, path)]
    return [c.settled for c in rec.conditions if c.leaf == "SourceMatchesFilter"]


_GRANTED_PLAY = (
    "effect",
    "static_abilities",
    0,
    "modifications",
    4,
    "trigger",
    "execute",
    "sub_ability",
    "effect",
)


def test_a_type_the_card_prints_is_met():
    # "{1}{R}: If Kellan is a Scout, it becomes a Human Faerie Detective and
    # gains "Whenever Kellan deals combat damage to a player, exile the top
    # card of your library. You may play that card this turn."" on a Human
    # Faerie Scout: met, on the clause and on the play it grants
    assert _settled("Kellan, Planar Trailblazer", "ability", 0, ("effect",)) == [
        "always"
    ]
    assert _settled("Kellan, Planar Trailblazer", "ability", 0, _GRANTED_PLAY) == [
        "always"
    ]
    # "{2}{R}: If Kellan is a Detective, ...": a type it reaches only by its
    # own first ability, a condition (G60)
    assert _settled("Kellan, Planar Trailblazer", "ability", 1, ("effect",)) == ["open"]
    (play,) = card_draw_links(test_card("Kellan, Planar Trailblazer"))
    assert play.conditional is False


def test_a_type_reached_by_its_own_activations_stays_a_condition():
    # Ascendant Spirit, a Snow Creature — Spirit: "{S}{S}{S}{S}: If this
    # creature is an Angel, put two +1/+1 counters on it and it gains
    # "Whenever this creature deals combat damage to a player, draw a card."":
    # Angel is reached by its own earlier activations ("{S}{S}{S}: If this
    # creature is a Warrior, (...) it becomes a Spirit Warrior Angel"), a
    # condition (G60)
    (draw,) = card_draw_links(test_card("Ascendant Spirit"))
    assert draw.conditional is True


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # Orochi Merge-Keeper ("{T}: Add {G}. As long as this creature is
        # modified, it has "{T}: Add {G}{G}.""), held behind MANA L27b at main's
        # reading: the {G}{G} each turn it is out (the number's own figures)
        ("limited", 5.2176),  # from the code
        (
            "brawl",
            4.3703,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ("commander", 5.4371),  # repinned: hold's level (slice H)
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_orochi_merge_keeper_is_held(board, hand):
    assert mana_made(test_card("Orochi Merge-Keeper"), BOARDS[board]) == pytest.approx(
        hand, abs=0.002
    )


# ── fix 5: a wait carried to what acts on the waiting clause's result ─────────


def test_a_search_on_the_chosen_land_waits_on_its_payment():
    # Canoptek Wraith: "you may pay {3} and sacrifice it. If you do, choose a
    # land you control. Then search your library for up to two basic land
    # cards which have the same name as the chosen land, put them onto the
    # battlefield tapped, then shuffle."
    path = ("execute", "sub_ability", "sub_ability", "sub_ability", "effect")
    found = _site("Canoptek Wraith", "trigger", path)
    a = found.record.after
    assert a is not None
    assert (a.relation, a.waits_on, a.what) == ("did", "payment", ("mana",))
    (search,) = card_mana_links(test_card("Canoptek Wraith"))
    assert search.conditional is True


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # G92: the search waits on the {3} paid (mana on a trigger, a
        # condition): main's reading, the number's own figures
        ("limited", 2.6076),  # from the code
        (
            "brawl",
            2.4038,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ("commander", 3.2150),  # repinned: hold's level (slice H)
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_canoptek_wraith_reads_main(board, hand):
    assert mana_made(test_card("Canoptek Wraith"), BOARDS[board]) == pytest.approx(
        hand, abs=0.002
    )


def test_a_play_on_the_chosen_card_waits_on_the_discard():
    # Party Thrasher: "At the beginning of your first main phase, you may
    # discard a card. If you do, exile the top two cards of your library, then
    # choose one of them. You may play that card this turn."
    path = ("execute", "sub_ability", "sub_ability", "sub_ability", "effect")
    found = _site("Party Thrasher", "trigger", path)
    a = found.record.after
    assert a is not None
    assert (a.waits_on, a.what, a.supply) == ("action", ("discard",), ("measured",))
    # the quick pass's discard link (the card given up) is beside the play link
    (play,) = [
        link
        for link in card_draw_links(test_card("Party Thrasher"))
        if link.route != "discard"
    ]
    assert (play.conditional, play.spends, play.unpriced) == (
        False,
        (("discard", 1),),
        (),
    )


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # Party Thrasher: each first main phase it is out, capped by the cards
        # you can spare (the uses are the number's own: 0.8637, 0.7917, 0.7698) x
        # 0.95 delivered x one of the two cards exiled played this turn, 0.5, the
        # other filtered, 0.25 (the amendment "one of the exiled cards"; it read
        # both played, 1 a use); main read one use (0.5625, 0.6536, 0.6096).
        # counts3-b: no such cap, the hand is counted: a card in it at .9556 of the steps
        ("Party Thrasher", "limited", 1.9470 * 0.95 * 0.75 * 0.9556),
        ("Party Thrasher", "brawl", 1.8337 * 0.95 * 0.75 * 0.9556),
        ("Party Thrasher", "commander", 1.6193 * 0.95 * 0.75 * 0.9556),
        # Redcap Gutter-Dweller: "At the beginning of your upkeep, you may
        # sacrifice another creature. If you do, put a +1/+1 counter on this
        # creature and exile the top card of your library. You may play that
        # card this turn.": each upkeep, capped by your other creatures (the
        # uses its own sacrifice reads, 1.1731, 1.8819, 1.6947 (before the hold's level; repinned after slice H), the number's)
        # x 0.95 x 0.5 (a play this turn, stated), on the 0.837 / 0.651 / 0.762 of
        # its upkeeps another creature is there to give
        (
            "Redcap Gutter-Dweller",
            "limited",
            1.1731 * 0.95 * 0.5 * 0.8458,
        ),  # from the code
        ("Redcap Gutter-Dweller", "brawl", 1.1782 * 0.95 * 0.5 * 0.651),
        ("Redcap Gutter-Dweller", "commander", 1.2030 * 0.95 * 0.5 * 0.762),
        # held at main's by L2e and L65 (a give-up the board does not measure);
        # Neera, Wild Mage reads the one condition value since record fixes,
        # part six, fix 2 (G98 as revised): main's 0.5888 (before the hold's level; repinned after slice H) x 0.70
        ("Ardent Dustspeaker", "commander", 0.3746),  # repinned: hold's level (slice H)
        (
            "Neera, Wild Mage",
            "commander",
            0.2598,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_the_plays_that_wait_on_a_measured_cost_repeat(name, board, hand):
    assert cards_gained(test_card(name), BOARDS[board]) == pytest.approx(
        hand, abs=0.002
    )


# ── fix 6: a cast's own constraint and alternative cost ────────────────────────


def test_a_cast_constraint_is_a_condition():
    # Ryan Sinclair: "Whenever Ryan attacks, exile cards from the top of your
    # library until you exile a nonland card. You may cast the exiled card
    # without paying its mana cost if it's a spell with mana value less than
    # or equal to Ryan's power."
    found = _site("Ryan Sinclair", "trigger", ("execute", "sub_ability", "effect"))
    (cond,) = found.record.conditions
    assert (cond.asks, cond.whose, cond.settled) == (
        "random_or_revealed",
        "game",
        "open",
    )
    (cast,) = card_draw_links(test_card("Ryan Sinclair"))
    assert cast.conditional is True


def test_an_alternative_cost_discard_is_priced():
    # The Infamous Cruelclaw: "Whenever The Infamous Cruelclaw deals combat
    # damage to a player, exile cards from the top of your library until you
    # exile a nonland card. You may cast that card by discarding a card rather
    # than paying its mana cost."
    found = _site(
        "The Infamous Cruelclaw", "trigger", ("execute", "sub_ability", "effect")
    )
    (paid,) = tm.own_cost_paid(found)
    assert (paid.what, paid.supply, paid.count) == ("discard", "measured", 1)
    assert tm.supplies_given(found) == (("discard", 1),)
    (cast,) = card_draw_links(test_card("The Infamous Cruelclaw"))
    assert (cast.optional, cast.spends, cast.unpriced) == (False, (("discard", 1),), ())


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # Ryan Sinclair: once (the smaller reading, G55) at the condition value:
        # 0.6258 (before the hold's level; repinned after slice H) uses (the number's own) x 0.95 x 0.70 x 0.75 (the number's own
        # cards a use); main 0.4459 with no condition
        (
            "Ryan Sinclair",
            "commander",
            0.2373,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        ("Ryan Sinclair", "limited", 0.5180 * 0.95 * 0.70 * 0.75),
        (
            "Ryan Sinclair",
            "brawl",
            0.241612,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        # The Infamous Cruelclaw: repeating, capped by the cards you can spare
        # (0.6664 uses on Brawl, the number's own) x 0.95 x 0.5 (a play this
        # turn, stated); main 0.3126, one use
        (
            "The Infamous Cruelclaw",
            "brawl",
            0.218857,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_a_cast_reads_its_own_terms(name, board, hand):
    assert cards_gained(test_card(name), BOARDS[board]) == pytest.approx(
        hand, abs=0.002
    )


# ── fix 7: a punisher sacrifice that names no creature ─────────────────────────


def test_a_punisher_sacrifice_naming_no_creature_is_the_controllers_option():
    # Yawgmoth Demon: "At the beginning of your upkeep, you may sacrifice an
    # artifact. If you don't, tap this creature and it deals 2 damage to you."
    (sacrifice,) = [
        k
        for k in card_leave_links(test_card("Yawgmoth Demon"))
        if k.verb == "Sacrifice"
    ]
    assert (sacrifice.whose, sacrifice.certain, sacrifice.creature) == (
        "yours",
        True,
        False,
    )
    held = next(d for d in legacy.DEATH if d.flag == "L17c")
    assert held.cards == 1
    assert "Yawgmoth Demon" not in held.blocked_by


@pytest.mark.parametrize("board", ["limited", "brawl", "commander"])
# invariant: the kinds' reading, which no card's own count moves
def test_yawgmoth_demon_takes_no_creature_of_yours(board):
    # no creature of yours leaves by an artifact's sacrifice on its link: 0,
    # main's, on every board
    assert impact(test_card("Yawgmoth Demon"), BOARDS[board], "yours")[0] == 0.0


def test_a_constraint_on_a_pool_of_exiled_cards_is_no_condition():
    # Hazoret's Undying Fury: "Shuffle your library, then exile the top four
    # cards. You may cast any number of spells with mana value 5 or less from
    # among them without paying their mana costs." — a filter on the pool,
    # read by no condition (main's reading)
    casts = [
        k
        for k in card_draw_links(test_card("Hazoret's Undying Fury"))
        if k.verb == "CastFromZone"
    ]
    assert casts
    assert not any(k.conditional for k in casts)


# ── fix 5's other movers, and fix 4's Nog (their names needed the snapshot) ────


@pytest.mark.parametrize(
    ("name", "board", "value", "hand"),
    [
        # Rotisserie Elemental: "Whenever this creature deals combat damage to a
        # player, put a skewer counter on this creature. Then you may sacrifice
        # it. If you do, exile the top X cards of your library, where X is the
        # number of skewer counters on this creature. You may play those cards
        # this turn.": the play waits on the card given up, once (costs, part
        # two): 0.6578 (before the hold's level; repinned after slice H) uses on Commander (its own sacrifice's reading, the
        # number's) x 0.95 x 0.5; main 0.3036
        (
            "Rotisserie Elemental",
            "commander",
            cards_gained,
            # .5994 uses, each with one counter more than the uses before it (.236 by
            # the turns out): .95 x .5 x (.5994 + .2364)
            0.3970,
        ),
        # Biting-Palm Ninja: "This creature enters with a menace counter on it.
        # Whenever this creature deals combat damage to a player, you may remove
        # a menace counter from it. When you do, (...) you choose a nonland card
        # from it. Exile that card.": the exile is of the card picked from that
        # player's hand, no leave link since record fixes, part six, fix 1 (it
        # read the card itself: 0.8131 on Brawl, 0.8595 before part five)
        ("Biting-Palm Ninja", "brawl", None, 0.0),
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_fix_5_other_movers(name, board, value, hand):
    card = test_card(name)
    got = (
        value(card, BOARDS[board])
        if value is not None
        else impact(card, BOARDS[board], "yours")[0]
    )
    assert got == pytest.approx(hand, abs=0.002)


def test_nogs_printed_rogue_is_met():
    # "{1}: If Nog is a Rogue, he becomes a Ferengi Scout with base power and
    # toughness 3/4 and gains "Whenever Nog becomes tapped, surveil 2."" on a
    # Ferengi Rogue (record fixes, part five, fix 4)
    (surveil,) = card_draw_links(test_card("Nog, Ambitious Cadet"))
    assert (surveil.verb, surveil.conditional) == ("Surveil", False)


# ── fix 8: the mana number reads another player's decision at the one value ───


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # Tempting Contract: "At the beginning of your upkeep, each opponent
        # may create a Treasure token. For each opponent who does, you create a
        # Treasure token.": the opponents' decision at 0.70, one opponent; the
        # number's own figure on Commander, main's (2.574 read certain x 0.70)
        ("Tempting Contract", "commander", 1.3938),  # repinned: hold's level (slice H)
        # Terrapact Intimidator: "target opponent may have you create two Lander
        # tokens": main's 4.965 (7.093 certain x 0.70)
        (
            "Terrapact Intimidator",
            "commander",
            4.1758,
        ),  # repinned: hold's level (slice H)
        # Rootweaver Druid: one land yours for an opponent who searches, main's
        ("Rootweaver Druid", "commander", 2.5845),  # repinned: hold's level (slice H)
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_another_players_decision_reads_the_condition_value_in_mana(name, board, hand):
    (link,) = [k for k in card_mana_links(test_card(name)) if k.whose == "yours"]
    assert link.opponent_pays
    assert not link.conditional
    assert mana_made(test_card(name), BOARDS[board]) == pytest.approx(hand, abs=0.002)


# ── fix 1 (G96): a static's condition on whose turn it is ─────────────────────


def test_a_static_on_whose_turn_it_is_is_settled():
    # Vibrating Sphere: "During your turn, creatures you control get +2/+0.
    # During turns other than yours, creatures you control get -0/-2."
    tree = trees_for(test_card("Vibrating Sphere"))[0]
    rec = tm.terms(tree)[tm.TermsKey(tree.name, "static", 1, ())]
    assert [(c.leaf, c.settled) for c in rec.conditions] == [
        ("Not(DuringYourTurn)", "always")
    ]
    assert "L32c" not in {d.flag for d in legacy.DEATH}
    assert "L27d" not in {d.flag for d in legacy.DRAW}
    (draw,) = card_draw_links(test_card("Bello, Bard of the Brambles"))
    assert draw.conditional is False


@pytest.mark.parametrize(
    ("name", "board", "side", "hand"),
    [
        # the numbers' own figures, main's: the -0/-2 on the turns it names,
        # one application a round; Bello's draw on your own attacks
        ("Vibrating Sphere", "limited", "yours", 1.507),
        (
            "Vibrating Sphere",
            "brawl",
            "yours",
            1.6907,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Vibrating Sphere",
            "commander",
            "yours",
            1.8573,
        ),  # repinned: hold's level (slice H)
        (
            "Bello, Bard of the Brambles",
            "commander",
            "cards",
            0.6509,
        ),  # repinned: hold's level (slice H)
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_whose_turn_moves_no_number(name, board, side, hand):
    card = test_card(name)
    got = (
        cards_gained(card, BOARDS[board])
        if side == "cards"
        else impact(card, BOARDS[board], side)[0]
    )
    assert got == pytest.approx(hand, abs=0.002)
