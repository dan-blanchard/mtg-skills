"""A trigger a card hands to the creature it is on goes off as often as its event comes
to that creature while the card is on one (ADR-0070's amendment of 2026-12-25 of that
name): one test a shape, on the public figures of real cards."""

import pytest

from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import own_counts as oc
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.families import (
    CARD_FAMILIES,
    FAMILIES,
    figures_of,
    times_used,
)
from mtg_utils._analysis.links.impact import BOARDS, BRAWL, COMMANDER, LIMITED
from mtg_utils._analysis.links.life import card_life_links
from mtg_utils.testkit import test_card

#: Limited read by the kinds' rates alone, and limited with the cards' own counts on.
KINDS, COUNTED = LIMITED, BOARDS["limited"]


def _figure(name: str, family: str, part: str, board=KINDS) -> float:
    fam = next(f for f in (*FAMILIES, *CARD_FAMILIES) if family in (f.label, f.name))
    found = figures_of(fam, test_card(name), board, None)
    return sum(f.value or 0 for f in found if f.part == part)


# ── how often the bearer's event comes ───────────────────────────────────────────
def test_the_bearers_attack():
    """A Treasure at every attack of the equipped creature: a creature of yours attacks
    .42 of its turns; the Pick-Axe is on one 2.05 own turns after the one it came on, and
    on that one where the mana pays the equip too (a creature there before it may attack,
    CR 302.6): 1.1 Treasures, not one a cast (.77)."""
    assert 1.0 < _figure("Diamond Pick-Axe", "mana", "made") < 1.2


def test_the_creature_it_brings_cannot_attack_at_once():
    """The Staff's Hero came this turn (CR 302.6), and the Staff stays on a creature 2.3
    own turns after it: .42 of those, .96 life. A hit is an attack nobody blocks (.75 of
    them): the Knife's .65 cards, under one a cast (.70)."""
    assert 0.88 < _figure("White Mage's Staff", "life", "yours") < 1.02
    assert 0.55 < _figure("Thief's Knife", "card draw", "yours") < 0.66


def test_every_combat_damage_of_the_bearer():
    """ "Whenever this creature deals combat damage": to a player or, blocked or
    blocking, to a creature (CR 510.1b to 510.1d): 1.3 times, 2 life each."""
    assert 2.4 < _figure("Quintessential Katana", "life", "yours") < 2.95


def test_a_hit_on_a_player_alone():
    """ "To a player or planeswalker" is no hit on the creature that blocks (1.35 with
    those, .72 at one a cast); and mana at each hit is not mana on every turn the Aura
    is out (3.7)."""
    assert 0.75 < _figure("The Reaver Cleaver", "mana", "made", COMMANDER) < 0.9
    assert 0.6 < _figure("Mark of Sakiko", "mana", "made", COMMANDER) < 0.8


def test_your_spells_while_it_is_on_a_creature():
    """1 damage a noncreature spell: 1.2 of them in the turns the Rod is on a creature in
    the average set, 1.4 at the rate of its own (.88 at once a cast); and +2/+0 for the
    turn, each time, for the Rapier."""
    assert 1.2 < _figure("Black Mage's Rod", "life", "theirs") < 1.6
    assert 0.35 < _figure("Red Mage's Rapier", "boosts", "yours") < 0.75


def test_a_counter_at_each_of_the_bearers_hits():
    """A connive's counter where the card discarded is no land: Security Bypass read
    none."""
    assert 0.3 < _figure("Security Bypass", "boosts", "counters placed") < 0.55


def test_a_step_of_the_player_who_has_the_bearer():
    """ "At the beginning of your upkeep, you lose 1 life" on an opponent's creature:
    each of their upkeeps while the Aura is there, from the one right after the cast
    (CR 113.8, 500.1); one player's, on a board of three opponents too."""
    assert 1.6 < _figure("Pillory of the Sleepless", "life", "theirs") < 2.6
    ours = _figure("Pillory of the Sleepless", "life", "theirs", COMMANDER)
    assert 1.6 < ours < 5


# invariant: a condition of the trigger itself is read by no family, so nothing is added
def test_a_trigger_under_a_condition_of_its_own_stays_as_it_was():
    """+10/+10 "if you have ten or more cards in hand" is no +10/+10 at each attack, and
    a creature seldom attacks alone (CR 506.5)."""
    assert _figure("Nerd Rage", "boosts", "yours", COMMANDER) == 0
    assert _figure("Voltaic Whip", "card draw", "yours", COMMANDER) < 0.95


# invariant: what gives the thing or its bearer up goes off once
@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        ("Sunfire Torch", "life", "aimed", 1.0, 1.4),
        ("Morgul-Knife Wound", "removal", "theirs", 0.4, 0.6),
    ],
)
def test_a_use_that_ends_it_is_one(name, family, part, low, high):
    assert low < _figure(name, family, part) < high


def test_the_uses_a_price_is_paid_at_are_the_uses_the_number_adds_up():
    """What reads how often a line is used (``families.times_used``: the prices paid at
    each use) reads the bearer's attacks and spells too, not one a cast (.83)."""
    life = next(f for f in FAMILIES if f.name == "life")
    for name, low, high in (
        ("White Mage's Staff", 0.9, 1.02),
        ("Black Mage's Rod", 1.1, 1.3),
        ("Quintessential Katana", 1.25, 1.45),
    ):
        card = test_card(name)
        (line,) = [k for k in card_life_links(card) if k.given_event is not None]
        used = times_used(life, card, line, "yours", KINDS)
        assert used is not None
        assert low < used < high


# ── its own count, on limited ────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # 1.88 attacks a copy, 1 life each
        ("White Mage's Staff", "life", "yours", 1.7, 1.9),
        # 1.98 a copy
        ("Diamond Pick-Axe", "mana", "made", 1.85, 2.1),
        # 1.17 offers a copy at least, .60 of them taken, 2 damage each
        ("Sunfire Torch", "life", "aimed", 1.3, 1.45),
        # a lower bound: the set's hits are too few to tell how many the log leaves out
        ("Sticky Fingers", "mana", "made", 1.2, 1.4),
    ],
)
def test_the_count_takes_its_place(name, family, part, low, high):
    assert low < _figure(name, family, part, COUNTED) < high


@pytest.mark.parametrize(
    ("name", "offers", "taken", "low", "high"),
    [
        # 2 damage and 1 damage each; the kind's own reading: 1.28 and .64
        ("Sunfire Torch", 1.17, 0.60, 1.3, 1.45),
        ("Spare Dagger", 1.23, 0.46, 0.5, 0.57),
    ],
)
def test_an_offer_listed_short_holds_by_the_ones_taken(name, offers, taken, low, high):
    """The log lists an offer that is taken less often than the set's other attacks, so
    the offers are a lower bound and the share taken an upper one; what was taken is all
    counted (CR 603.12), and our reading comes up to it and down to it."""
    card = test_card(name)
    (line,) = card_life_links(card)
    counted = oc.where_read(card, line, COUNTED).own_use
    assert counted.word == "at least: the log lists such triggers short"
    assert round(sum(counted.uses), 2) == offers
    assert round(counted.taken, 2) == taken
    assert low < _figure(name, "life", "aimed", COUNTED) < high
    # a second reading of the copy takes the count no more
    assert any(held.endswith("|handed") for held in oc.held_lines(card))


def test_no_more_treasures_are_held_than_the_count_makes():
    """The count is of all the card's casts: 1.98 Treasures a copy, held once from the
    turns they were made on, find a use for 1.22 of their mana (each of fifteen cast
    turns held the whole count: 1.88). Sticky Fingers' 1.29 at least: .79."""
    assert 1.1 < _figure("Diamond Pick-Axe", "mana", "had a use", COUNTED) < 1.4
    assert 0.7 < _figure("Sticky Fingers", "mana", "had a use", COUNTED) < 0.95


def test_what_other_cards_set_off_is_not_raised_to_its_holders():
    """1.84 noncreature spells a copy in the decks that hold the Rod: those are built
    round it, so the average deck's stand (decision 259)."""
    card = test_card("Black Mage's Rod")
    (line,) = oc.handed_lines(card)
    assert line.mark == oc.PRINTED_ONLY
    assert _figure("Black Mage's Rod", "life", "theirs", COUNTED) < 1.84


def test_a_paragraph_that_hands_out_two_triggers_has_no_count():
    """One count of the paragraph cannot tell which of its triggers went off."""
    assert oc.handed_lines(test_card("Astrologian's Planisphere")) == ()


def test_a_price_the_other_player_pays_is_no_use_of_yours():
    """ "{7}: Hold for Ransom's controller sacrifices it and draws a card": the
    creature's controller alone may activate it (CR 602.2; its ruling of 2022-04-29) and
    pays (CR 602.1a), so the card comes as often as they were seen to: 21,698 times in
    102,627 copies held, .21, and .95 of it is had in time. A use of your own at seven
    mana gave .53, more than there are Auras that left: .51 of the .80 that came."""
    card = test_card("Hold for Ransom")
    (link,) = card_draw_links(card)
    assert (link.whose, link.to_granter, link.repeatable) == ("yours", True, False)
    assert (link.mana_in, link.costs, link.conditional) == (0, (), False)
    counted = oc.where_read(card, link, COUNTED).own_use
    assert 0.20 < sum(counted.uses) < 0.22
    assert 0.17 < _figure("Hold for Ransom", "card draw", "yours", COUNTED) < 0.22
    assert _figure("Hold for Ransom", "card draw", "theirs", COUNTED) == 0


@pytest.mark.parametrize("board", [KINDS, BRAWL, COMMANDER])
def test_what_another_player_pays_for_has_no_rate(board):
    """Where nobody counted it there is no figure, and its word says why: never the rate
    of an ability of yours."""
    card = test_card("Hold for Ransom")
    (link,) = card_draw_links(card)
    assert _figure("Hold for Ransom", "card draw", "yours", board) == 0
    assert di.unread_word(link, card, board) == di.THEY_PAY


# invariant: "you" in an ability handed out is who has it, on the base too
def test_an_ability_its_own_holder_gains_by_is_priced_as_before():
    """ "Equipped creature has '{4}: Draw a card.'" (Diviner's Wand): who draws is who
    has the creature and pays, not who controls the Equipment."""
    wand = test_card("Diviner's Wand")
    (link,) = (one for one in card_draw_links(wand) if one.route == "draw")
    assert (link.mana_in, link.repeatable) == (4, True)
    assert di.unread_word(link, wand, COMMANDER) == ""
    assert _figure("Diviner's Wand", "card draw", "yours", COMMANDER) > 0


def test_the_count_is_read_on_limited_alone():
    """The kind's own reading on Commander: more than one a cast (.78), and not the 1.78
    limited's games give."""
    kinds = _figure("White Mage's Staff", "life", "yours", COMMANDER)
    assert 0.95 < kinds < 1.3


def test_a_count_no_line_answers_is_an_orphan(monkeypatch):
    """What the file says a paragraph hands on, and no paragraph of the card does."""
    card = test_card("White Mage's Staff")
    entry = oc.table()["cards"][card["oracle_id"]]
    monkeypatch.setattr(oc, "table", lambda: {"cards": {card["oracle_id"]: entry}})
    assert oc.orphans() == ()
    entry = {**entry, "handed": {"0|0123456789abcdef": {}}}
    assert oc.orphans() == (("White Mage's Staff", "0|0123456789abcdef|handed"),)
