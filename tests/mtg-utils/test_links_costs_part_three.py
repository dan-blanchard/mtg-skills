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
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import labels
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.impact import BOARDS, impact, refill_paid
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils._analysis.links.supplies import Refill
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
        # 1.9000 x 0.2866 = 0.5445.
        ("Soul Stair Expedition", "cards", 0.50, 0.59),
        # down: main 0.522 (0.5792 a use over 0.9013 uses); a use every third upkeep
        # from the third turn after it arrives, while it is out: 0.3774 uses, 0.5792 x
        # 0.3774 = 0.2186 (the per-use worth taken flat).
        ("Thorn Thallid", "theirs", 0.17, 0.25),
        # up: main 0.713 (one use); two energy as it enters, one a use: two uses a
        # copy, read as the counters a card enters with are, 2 x 0.9189 (the copies
        # cast, by the share of games reaching their turn) = 1.8378 mana.
        ("Servant of the Conduit", "mana", 1.80, 1.88),
        # down, out of Commander's removal row: two energy an attack (0.42 of your
        # turns from the next), three a use: 0.1918 uses, main's 0.8051 a use: 0.1544.
        ("Synth Eradicator", "theirs", 0.10, 0.19),
        # down, out of Commander's removal row: an oil counter on each noncreature
        # spell (the broad cast rate: 0.2558 the arrival round, 0.812 a turn out),
        # three a use: 0.1918 uses; its kill rides on the draw's discard (main 0.520).
        ("Serum-Core Chimera", "cards", 0.02, 0.06),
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
        # counters on Umezawa's Jitte": its producer is a carried trigger (G51/G73),
        # which the board does not rate here; main's one use.
        ("Umezawa's Jitte", 0.508),
        # held: "{T}, Pay {E}{E}: ..." and "{T}, Pay eight {E}: ..." share the four
        # energy it enters with; main's one use.
        ("Aethertorch Renegade", 0.363),
    ],
)
def test_item_1_a_held_card_keeps_mains_reading(name, main):
    assert impact(test_card(name), COMMANDER, "theirs")[0] == pytest.approx(
        main, abs=5e-4
    )


@pytest.mark.parametrize(
    ("name", "boards"),
    [
        ("Thorn Thallid", ("limited", "brawl", "commander")),
        ("Synth Eradicator", ("limited", "brawl", "commander")),
        ("Serum-Core Chimera", ("limited", "brawl", "commander")),
        ("Aethersquall Ancient", ("limited",)),
    ],
)
def test_item_1_row_crossings(name, boards):
    """Each leaves the removal row on these boards (main counted it there)."""
    card = test_card(name)
    assert not any(labels.removes_for_a_row(card, BOARDS[b]) for b in boards)
