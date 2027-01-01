"""Costs, part three (ADR-0070's amendment "costs, part three: a cost the card supplies
itself is a delay, and the kinds other rulings price"): what each item puts on the links,
and each mover's number through the public entry on the real Commander board, inside a
two-sided range narrower than its move, around a value worked by hand from the card's
text and the board's inputs (``~/mtg/tuner-work/cause-graph/impact/costs-3/hand.py``:
the board's raw arrival shares, reaches, stays, land drops and cast and attack rates,
the formula written out there; a per-use worth, where one is needed, is main's own
number over main's uses).

Item 1: a cost the card supplies itself is a delay (the owner's G85: "a cost a card
supplies itself (its own counters, its own tokens, its own energy) reads as a DELAY, not
a chance"): the ability goes off once the card's own producing trigger, at the rate the
board already has for it, has paid for a use, and again as often as it refills
(``supplies.Refill``, ``deaths.own_refill``, ``impact.refill_paid``).

Item 2: a cost on the card itself that is always payable. Its return to its owner's
hand is priced as its sacrifice is and goes off once (the owner's G54 and G81's reason;
``reads._SELF_REMOVALS``); exerting it is the untap it skips (CR 701.43a; the owner's
G88): a tap ability that exerts it reads its rate p a turn as p / (1 + p)
(``deaths.EXERTED``, ``impact.skipped_untap``); a counter put on it and its untap symbol stay held, no ruling
pricing them.

Item 3: costs other rulings already price by a measured supply. A card exiled from the
hand as an activation cost is a discard's payment (the owner's G83; ``supplies.
activation_spend``); a plain creature of yours exiled as the cost is a creature given up
(the creature-cost ruling; ``supplies.exiles_your_creature``, counted by ``deaths.
creatures_sacrificed``). Zombie Assassin's "and this creature", which phase writes as a
graveyard card of no kind, stays held.
"""

from __future__ import annotations

import math

import pytest

from mtg_utils._analysis.links import at_once, labels
from mtg_utils._analysis.links.deaths import (
    EXERTED,
    _refill_event,
    card_death_links,
    card_leave_links,
)
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.families import card_row
from mtg_utils._analysis.links.impact import (
    BOARDS,
    bodies,
    impact,
    refill_paid,
    skipped_untap,
)
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils._analysis.links.supplies import Refill
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

COMMANDER = BOARDS["commander"]

# ── item 1: a cost the card supplies itself is a delay ─────────────────────────


@pytest.mark.parametrize(
    ("name", "refill"),
    [
        # "At the beginning of your upkeep, put a spore counter on this creature.
        # Remove three spore counters from this creature: It deals 1 damage to any
        # target."
        ("Thorn Thallid", Refill(each=3, per=1, event="step:Upkeep")),
        # "Whenever this creature attacks, exile the top card of your library. You may
        # get {E}{E} ... {T}, Pay {E}{E}{E}: This creature deals 3 damage to any target."
        ("Synth Eradicator", Refill(each=3, per=2, event="combat:attacks")),
    ],
)
def test_item_1_a_cost_the_card_supplies_itself_is_its_refill(name, refill):
    """The link carries the refill as its ``counter_uses`` and no count-once word."""
    links = [k for k in card_leave_links(test_card(name)) if k.delivery == "activated"]
    assert links
    assert all(k.counter_uses == refill and not k.unpriced for k in links)


def test_item_1_the_refill_pays_on_the_rate_of_its_event():
    """Three spore counters a use, one each upkeep from the turn after it arrives
    (the arrival turn's upkeep has passed, CR 500.1): paid on turns 6, 9 ... of a
    copy cast on turn 3; a landfall quest counter at the board's land drops from
    the turn after (Commander's table: 0.958, 0.869, 0.756, 0.637 on own turns 3 to
    6; 2.583 by turn 5, 3.220 by turn 6) pays first on turn 6 for a copy cast on
    turn 2."""
    upkeep = refill_paid(Refill(each=3, per=1, event="step:Upkeep"), 3, COMMANDER)
    assert upkeep[:2] == ((6, 1), (9, 1))
    landfall = refill_paid(Refill(each=3, per=1, event="landfall"), 2, COMMANDER)
    assert landfall[0] == (6, 1)
    # a start alone that never reaches a use pays none
    assert refill_paid(Refill(each=8, start=4), 2, COMMANDER) == ()


@pytest.mark.parametrize(
    ("name", "read", "low", "high"),
    [
        # down: "Landfall — ... you may put a quest counter on this enchantment.
        # Remove three quest counters from this enchantment and sacrifice it: Draw two
        # cards." Main 1.667 (one use as it arrives, 0.8773 uses a copy, 1.9001 cards
        # a use); a use on the first turn three landfalls have come, while it is out:
        # 0.2512 uses, 1.9001 x 0.2512 = 0.4772.
        ("Ior Ruin Expedition", "cards", 0.44, 0.52),
        # down: the same, "Return up to two target creature cards from your graveyard
        # to your hand": main 1.692, 0.8905 uses, 1.9000 a use; delayed 0.2866 uses:
        # 1.9000 x 0.2866 = 0.5445. (before the hold's level; repinned after slice H)
        (
            "Soul Stair Expedition",
            "cards",
            0.21,
            0.245,
        ),  # repinned: the graveyard's share (G594)
        # down: main 0.522 (one use). The refill pays every third upkeep from the
        # third turn after it arrives, while it is out: 0.3774 uses; its own use rate
        # binds below that, 0.2614 uses (``paced`` takes the smaller), at 0.794 a
        # use: 0.208 (the verifier of fix round 1).
        ("Thorn Thallid", "theirs", 0.128, 0.188),  # repinned: hold's level (slice H)
        # up: main 0.713 (one use); two energy as it enters, one a use: two uses a
        # copy, read as the counters a card enters with are, 2 x 0.9189 (the copies
        # cast, by the share of games reaching their turn) = 1.8378 mana. (before the hold's level; repinned after slice H)
        (
            "Servant of the Conduit",
            "mana",
            1.51,
            1.58,
        ),  # repinned: hold's level (slice H)
        # down, out of Commander's removal row: an oil counter on each noncreature
        # spell (own_cast_rates: about .45 a turn out), three a use, read as a DELAY
        # (G85) of seven turns: next to nothing. LOW: three such spells come in one stay
        # of eight, .10 cards by hand; its kill rides on the draw's discard, made as
        # often as the kill is counted and not at every draw.
        ("Serum-Core Chimera", "cards", 0.011, 0.02),
    ],
)
def test_item_1_movers_read_on_commander(name, read, low, high):
    card = test_card(name)
    value = {
        "theirs": lambda: impact(card, COMMANDER, "theirs")[0],
        "cards": lambda: cards_gained(card, COMMANDER),
        "mana": lambda: mana_made(card, COMMANDER),
    }[read]()
    assert low <= value <= high


@pytest.mark.parametrize(
    ("name", "main"),
    [
        # held: "Whenever equipped creature deals combat damage, put two charge
        # counters on Umezawa's Jitte": combat damage to anything has no combat rate
        # on the board (``_refill_event`` reads none); main's one use.
        ("Umezawa's Jitte", 0.4736),  # repinned: hold's level (slice H)
        # held: "{T}, Pay {E}{E}: ..." and "{T}, Pay eight {E}: ..." share the four
        # energy it enters with; main's one use.
        ("Aethertorch Renegade", 0.2757),  # repinned: hold's level (slice H)
    ],
)
def test_item_1_a_held_card_keeps_mains_reading(name, main):
    assert impact(test_card(name), COMMANDER, "theirs")[0] == pytest.approx(
        main, abs=5e-4
    )


@pytest.mark.parametrize(
    ("board", "low", "high"),
    [
        # Haste: "Whenever this creature attacks, (...) You may get {E}{E} (...) {T},
        # Pay {E}{E}{E}: This creature deals 3 damage to any target." It can attack
        # the turn it arrives (CR 702.10b), so its energy comes from that turn: two an
        # attack at the board's attack rate 0.42, three a use. Hand
        # (``costs-3/hand2.py``): the uses that supply pays for while it is out,
        # limited 0.2735, Brawl 0.4185, Commander 0.3394 (0.1709, 0.2774, 0.2172
        # counting from the next turn), are more than its use rate gives from the
        # turn the energy first pays a use: 0.1776, 0.2881, 0.2263 uses, at 0.836,
        # 0.603, 0.973 a use = 0.1485, 0.1737, 0.2203 (the verifier of fix round 2;
        # the energy's uses at a flat worth, 0.1455, 0.1703, 0.2150, do not bind). Main 0.523,
        # 0.487, 0.711 (one aimed use as it arrives); out of limited's and
        # Commander's removal rows, still in Brawl's (its line 0.16). (9.115 turns; repinned after slice L)
        ("limited", 0.13, 0.16),
        (
            "brawl",
            0.106,
            0.121,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ("commander", 0.156, 0.179),  # repinned: hold's level (slice H)
    ],
)
def test_item_1_synth_eradicator_attacks_the_turn_it_arrives(board, low, high):
    card = test_card("Synth Eradicator")
    assert low <= impact(card, BOARDS[board], "theirs")[0] <= high


def test_item_1_a_block_and_haste_come_the_round_it_arrives():
    """The refill's combat on the turn its card arrives is read as a link of
    that combat is (``impact.sick_wait``): in full where its trigger does not
    wait (haste, or a block alone: CR 302.6 holds back only an attack and a
    {T} or {Q} ability), none where only its attack does."""
    rate = COMMANDER.attack_rate
    hasty = refill_paid(Refill(each=1, per=1, event="combat:attacks"), 3, COMMANDER)
    sick = refill_paid(
        Refill(each=1, per=1, event="combat:attacks", sick=True), 3, COMMANDER
    )
    assert hasty[0][0] == 3 + math.ceil(1 / rate - 1e-9) - 1
    assert sick[0][0] == hasty[0][0] + 1
    # a trigger on its attack or its block (Savvy Hunter's "attacks or
    # blocks") that waits out summoning sickness still blocks the round it
    # arrives: that round at its block's share of the event's rate
    # (``Board.combat_rate(attacking=False)``: Commander's 0.10 a round), so
    # twenty a block pay two uses on the arrival turn, none without the share
    blocks = refill_paid(
        Refill(each=1, per=20, event="combat:attacksorblocks", sick=True),
        3,
        COMMANDER,
    )
    assert blocks[0][0] == 3
    assert blocks[0][1] == round(20 * COMMANDER.blocks)


def test_item_1_whenever_you_attack_is_no_own_attack():
    """ "Whenever you attack a player, put a charge counter on this artifact."
    (Long-Range Sensor, an artifact): a player's attack, not the card's own,
    which the board's attack rate (a creature able to attack) does not rate:
    held at main's one use, 0.826 cards on Commander."""
    card = test_card("Long-Range Sensor")
    assert cards_gained(card, COMMANDER) == pytest.approx(
        0.6817, abs=5e-4
    )  # repinned: hold's level (slice H)


@pytest.mark.parametrize(
    ("name", "boards"),
    [
        ("Thorn Thallid", ("limited", "brawl", "commander")),
        ("Synth Eradicator", ("limited", "commander")),
        ("Serum-Core Chimera", ("limited", "brawl", "commander")),
        ("Aethersquall Ancient", ("limited",)),
    ],
)
def test_item_1_row_crossings(name, boards):
    """Each leaves the removal row on these boards (main counted it there)."""
    card = test_card(name)
    assert not any(labels.removes_for_a_row(card, BOARDS[b]) for b in boards)


def test_item_1_synth_eradicator_leaves_brawls_removal_row():  # repinned: Brawl length 8.225 (slice L): it stayed on the 9.115-turn board, and now falls under the line
    assert not labels.removes_for_a_row(test_card("Synth Eradicator"), BOARDS["brawl"])


# ── item 2: a cost on the card itself that is always payable ───────────────────


def test_item_2_a_return_of_the_card_itself_is_priced_and_goes_off_once():
    """ "{1}{G}, {T}, Return Shigeki to its owner's hand: Reveal the top four
    cards of your library. You may put a land card from among them onto the
    battlefield tapped." The card itself given up, always payable and no
    condition, goes off once (the owner's G54 and G81's reason): no count-once
    word, and the link does not repeat, as a use whose cost sacrifices the card."""
    card = test_card("Shigeki, Jukai Visionary")
    (link,) = [k for k in card_mana_links(card) if k.delivery == "activated"]
    assert not link.unpriced
    assert not link.repeatable


@pytest.mark.parametrize(
    ("name", "read", "low", "high"),
    [
        # "{T}, Return this creature to its owner's hand: Destroy target creature."
        # Main read the count-once ceiling: the smaller of one use (timed: an
        # activated ability counted once is aimed, 0.5726) and its repeating
        # reading (0.5260); now the one use an ability that ends its card has:
        # 0.5726, up.
        ("Ovinomancer", "theirs", 0.426, 0.445),  # repinned: hold's level (slice H)
        # "{2}{W}, {T}, Exert this creature: Exile another target creature until
        # this creature leaves the battlefield." Exerted, it skips its next untap
        # (CR 701.43a): each turn's use rate p of its {2}{W} tap (the board's table,
        # from the turn after it arrives) read as p / (1 + p) (the owner's G88):
        # 0.3793 uses, at the worth of one repeating use taken flat from the first
        # build (0.2461 over its halved 0.2477 uses, 0.9934): 0.3769. Main 0.4922.
        # Its exile lasts while the Angel stays: 0.267 x 0.666 = 0.178 by hand
        # (``impact/exile-until/hand.fix.txt``).
        (
            "Angel of Condemnation",
            "theirs",
            0.170,
            0.186,
        ),  # repinned: hold's level (slice H); an exile until the card leaves
        # "{T}, Exert this creature: It deals 1 damage to target creature." p is
        # the PLAIN tap ability's rate (a creature's tap, the exert left out of the
        # use kind: G88, which rate), p / (1 + p): 0.5271 uses x 0.7164 = 0.3776; (before the hold's level; repinned after slice H)
        # main 0.3627 (one use).
        (
            "Fervent Paincaster",
            "theirs",
            0.274,
            0.300,
        ),  # repinned: hold's level (slice H)
    ],
)
def test_item_2_movers_read_on_commander(name, read, low, high):
    assert low <= impact(test_card(name), COMMANDER, read)[0] <= high


def test_item_2_exert_is_a_skipped_untap():
    """The exerting ability's link says so (``untapped_by`` ``exerted``), and
    the number reads its tap ability's rate p a turn as p / (1 + p)
    (``impact.skipped_untap``)."""
    links = [
        k
        for k in card_leave_links(test_card("Fervent Paincaster"))
        if k.delivery == "activated" and k.narrowed == ()
    ]
    assert any(k.untapped_by == EXERTED for k in links)
    # one turn lost after each use: every other turn where it is used each
    # turn it could be, nearly its rate where seldom used (the owner's G88)
    assert skipped_untap(1.0) == pytest.approx(1 / 2)
    assert skipped_untap(0.1) == pytest.approx(0.1 / 1.1)


@pytest.mark.parametrize(
    ("name", "read", "main"),
    [
        # held, (c): "Put a -0/-1 counter on this creature: Add {G}. Activate only
        # once each turn." Its own toughness bounds the uses; no ruling prices it.
        ("Wall of Roots", "mana", 0.7728),  # repinned: hold's level (slice H)
        # held, (c): "{2}, {T}, Put a page counter on this artifact: Draw a card."
        # and "When there are four or more page counters on this artifact, exile
        # it": four uses at most; no ruling prices it.
        ("Mazemind Tome", "cards", 0.7763),  # repinned: hold's level (slice H)
        # held, (c): "{2}{R}, {Q}: ... damage equal to its power to any target." The
        # untap symbol asks it be tapped first (CR 107.6); no ruling prices it.
        ("Hateflayer", "theirs", 0.2649),  # repinned: hold's level (slice H)
    ],
)
def test_item_2_held_kinds_keep_mains_reading(name: str, read: str, main: float):
    card = test_card(name)
    value = {
        "theirs": lambda: impact(card, COMMANDER, "theirs")[0],
        "cards": lambda: cards_gained(card, COMMANDER),
        "mana": lambda: mana_made(card, COMMANDER),
    }[read]()
    assert value == pytest.approx(main, abs=5e-4)


@pytest.mark.parametrize(
    ("name", "boards"),
    [
        # limited: 0.200 x 0.704 = 0.141, under the row's line (an exile until
        # the card leaves)
        ("Angel of Condemnation", ("limited", "commander")),
    ],
)
def test_item_2_row_crossings(name, boards):
    """It leaves the removal row on these boards (main counted it there):
    Angel of Condemnation stays in Brawl's, and Fervent
    Paincaster in every row it was in (the skipped untap on the plain tap's
    rate, G88)."""
    card = test_card(name)
    assert not any(labels.removes_for_a_row(card, BOARDS[b]) for b in boards)


# ── item 3: costs other rulings already price by a measured supply ─────────────


def test_item_3_a_card_exiled_from_the_hand_is_a_discards_payment():
    """ "Exile a card from your hand: Add {B}{B} or {G}{G}." (Cadaverous Bloom): a
    card exiled from the hand is paid from the spare cards held (the owner's G83,
    by G63's reason): the mana link spends one spare card a use, no count-once
    word."""
    (link,) = card_mana_links(test_card("Cadaverous Bloom"))
    assert not link.unpriced
    assert link.spends == (("discard", 1),)


def test_item_3_a_creature_of_yours_exiled_is_a_creature_given_up():
    """ "Exile a creature you control: Add X mana of any one color, where X is 1
    plus the exiled creature's mana value." (Food Chain): the creature is given
    up as a sacrificed one is (the owner's ruling on an optional creature cost),
    capped by the creatures you have; its amount, counted off the exiled
    creature, still holds it to one use: main's 0.869 mana on Commander."""
    (link,) = card_mana_links(test_card("Food Chain"))
    assert link.sacrifices == 1
    assert "an exile from a graveyard or hand" not in link.unpriced
    assert mana_made(test_card("Food Chain"), COMMANDER) == pytest.approx(
        2.0712,  # shapes-7: a counted amount comes at every use
        abs=5e-4,  # repinned: hold's level (slice H)
    )


def test_item_3_mover_cadaverous_bloom():
    """Up: main 1.667 (one use). Repeating, capped by the spare cards over the
    turns it is out (a rock's stay, mana value 5): 1.6400 cards, two mana each:
    3.2799 mana on Commander."""
    assert (
        2.27 <= mana_made(test_card("Cadaverous Bloom"), COMMANDER) <= 2.39
    )  # repinned: hold's level (slice H)


# invariant: phase says it since v0.155.0, and the base has that pin
def test_item_3_zombie_assassin_exiles_itself():
    """ "{T}, Exile two cards from your graveyard and this creature: Destroy target
    nonblack creature." Since v0.155.0 phase writes "and this creature" as the card
    itself, where it was a third graveyard card of no kind: two cards are asked of the
    graveyard, and two are there more often than three (.3065 with three). One use of
    a body cast .74 of games, there and ready a turn later about .6, with a nonblack
    creature to take .915 and the two cards about .9: .37."""
    card = test_card("Zombie Assassin")
    (link,) = card_death_links(card)
    assert link.spends == (("graveyard", 2),)
    assert 0.32 <= impact(card, COMMANDER, "theirs")[0] <= 0.42


@pytest.mark.parametrize(
    ("name", "board"),
    [
        ("Angel of Condemnation", "brawl"),
        # 0.1741 / 0.2372 by hand (limited / Brawl; ``costs-3/hand3.py``) over the
        # line 0.16
        ("Fervent Paincaster", "limited"),
        ("Fervent Paincaster", "brawl"),
    ],
)
def test_item_2_exerted_cards_stay_in_these_rows(name, board):
    assert labels.removes_for_a_row(test_card(name), BOARDS[board])


def test_item_1_a_card_type_sacrificed_is_no_refill():
    """The delay applies only where the cost names the kind of token the card
    makes (the owner's delegated G89): "{1}{U}, Sacrifice two artifacts: Draw a
    card." (Sai, Master Thopterist) names a card type, which G85 keeps at one
    use: main's 0.668 cards on Commander; "Sacrifice an artifact" (Pia and
    Kiran Nalaar) carries no refill; "Sacrifice a Goblin" (Siege-Gang
    Commander) does."""
    sai = test_card("Sai, Master Thopterist")
    # by hand 0: its two artifacts are its own Thopters, whose supply is unread
    assert cards_gained(sai, COMMANDER) == 0
    (draw,) = (
        k
        for unit in card_row(sai, COMMANDER)["units"]
        for k in unit["links"]
        if k["family"] == "draw"
    )
    assert draw["why"] == at_once.OWN_MAKING
    pia = card_leave_links(test_card("Pia and Kiran Nalaar"))
    assert all(k.counter_uses is None for k in pia if k.delivery == "activated")
    gang = card_leave_links(test_card("Siege-Gang Commander"))
    assert any(
        k.counter_uses == Refill(each=1, start=3)
        for k in gang
        if k.delivery == "activated"
    )


def test_item_1_an_equipments_carried_combat_is_no_refill_rate():
    """ "Whenever equipped creature deals combat damage to a player, (...)"
    (Sword of Fire and Ice): the creature's combat comes only while the
    Equipment is attached, which the board's combat rate does not read (G51,
    G73), so it is no producing event a refill reads (no card of today's bulk
    makes its own cost's supply so; the hold is structural)."""
    card = test_card("Sword of Fire and Ice")
    (tree,) = trees_for(card)
    carried = [u for u in tree.units if u.trigger_event == "deals_damage"]
    assert carried
    assert all(_refill_event(tree, u) is None for u in carried)


def test_item_2_the_token_count_keeps_exert_as_a_cost():
    """ "{T}, Exert this creature: Create a 1/1 white Warrior creature token
    with vigilance." (Steward of Solidarity): the token count reads no skipped
    untap, so it keeps exert as another cost in its use kind (``bodies``,
    ``deaths.ability_use_kind(exert_is_cost=True)``): main's 0.569 tokens on
    Commander (the backlog: what it should read)."""
    assert bodies(test_card("Steward of Solidarity"), COMMANDER) == pytest.approx(
        0.4788,
        abs=5e-4,  # repinned: hold's level (slice H)
    )
