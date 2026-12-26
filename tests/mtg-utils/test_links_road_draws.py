"""An explore's land with no deck, a hand's loss under a condition, both ends of one
trigger, an opponent's discard in one of two arms or counted, the empty hand, a spell's
own discard price (ADR-0070's amendment "a hand's losses under their conditions").
Hand values: a cast of a three-mana or cheaper card a seen copy is about .8 on limited;
the condition value .7, the land share .425, a filtered card .25."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import draws, opened
from mtg_utils._analysis.links.impact import BOARDS, LIMITED
from mtg_utils.testkit import test_card

# (``LIMITED``: the kinds' reading; a card's own count is
# ``test_links_own_door.py``'s)
BRAWL = BOARDS["brawl"]


def _gained(name: str, board=LIMITED) -> float:
    return di.cards_gained(opened.as_read(test_card(name), "draw"), board)


def _lost(name: str, board=LIMITED) -> di.CardsLost:
    return di.cards_lost(opened.as_read(test_card(name), "draw"), board)


@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # .83 of an explore a copy: .425 of a land and .575 of a filtered card at .25
        ("River Herald Scout", LIMITED, 0.42, 0.52),
        ("River Herald Scout", BRAWL, 0.36, 0.46),
        # a Map is cracked .70 of the time
        ("Spyglass Siren", LIMITED, 0.29, 0.39),
        # two drawn; two discarded, or one artifact (.301 of EOE's spells, .173 of a deck)
        # at 1 - .827 ** 5 = .61, the card itself out of the hand, a quarter for each
        # swapped: .795 casts x (.61 + .25 x 1.39) = .76
        (
            "Alpharael, Dreaming Acolyte",
            LIMITED,
            0.72,
            0.82,
        ),
        # a creature with flying (.343 x .11) or a spell (.158) in a hand of six: .74
        ("Steamcore Scholar", LIMITED, 0.75, 0.93),
        # two drawn, one discarded at .7 of the casts
        ("Tainted Indulgence", LIMITED, 1.0, 1.2),
        # it comes and it goes, a card each
        ("Cryogen Relic", LIMITED, 1.4, 1.65),
        # X of twice X cards, X at the stated three, and the other three a quarter each
        ("Stargaze", LIMITED, 2.1, 2.7),
        # three cards with three Lessons buried (.099 of its casts), else one and two
        # filtered: .743 x (3 x .099 + 1.5 x .901) = 1.225
        ("Accumulate Wisdom", LIMITED, 1.1, 1.35),
        # cast from the hand it keeps one of three, two filtered: (1 + 2 x 0.25) x 0.95 x 0.78 = 1.115 (the
        # "put each of them" arm is a cast from elsewhere, none of the counted ones)
        ("See the Truth", LIMITED, 1.05, 1.18),
        # the spell's five mana once: .605 counted casts (G731), .174 of them of mana
        # value 5 or more by turn (every spell's; .11 of the instants and sorceries
        # printed, .25 of SOS's), x .95 x .75: .075
        ("Elemental Mascot", LIMITED, 0.066, 0.09),
        # five differently named lands: .004 of turns 4, .083 of turns 7
        ("Seven of Nine, Unassimilated", LIMITED, 0.53, 0.59),
        # seven cards in YOUR graveyard: .017 of turns 6, .180 of turns 8
        ("Shoreline Looter", LIMITED, 0.17, 0.23),
        # the discard falls away on that one alone: .714 counted casts (G731) x .95 x
        # (.17 of them a card each, the rest a quarter): .253
        ("Muse Seeker", LIMITED, 0.225, 0.28),
        # an opponent's hand is seldom empty
        ("Refurbished Familiar", LIMITED, 0.01, 0.1),
        # he is a Bear and makes one a turn: two others asked, .7 ** 2 of two cards on
        # .69 of his turns (the average deck holds no Bear: .004)
        ("Beorn the Fierce", LIMITED, 0.6, 0.75),
    ],
)
# invariant: the kinds' reading, which no card's own count moves
# invariant: the other rows stay; Search for Blex left them (test_links_least)
def test_the_cards_gained(name, board, low, high):
    assert low < _gained(name, board) < high


@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # one card at every cast, whichever arm is met
        ("Thought-Stalker Warlock", LIMITED, 0.65, 0.85),
        ("Refurbished Familiar", LIMITED, 0.65, 0.85),
        # as often as it attacks
        ("Aclazotz, Deepest Betrayal // Temple of the Dead", LIMITED, 0.28, 0.46),
        # .67 of a cast; three in ten discard, the rest pay 3 life
        ("The Death of Gwen Stacy", LIMITED, 0.17, 0.23),
        # no "may": the discard is what the other arm asks about
        ("Traumatic Revelation", LIMITED, 0.45, 0.62),
        # a nonland card of mana value three or more in a hand of four or so
        ("Pelakka Predation // Pelakka Caverns", LIMITED, 0.4, 0.62),
        # half of three and a half cards at .67 of a cast
        ("Rush of Dread", LIMITED, 0.85, 1.3),
        ("Rush of Dread", BRAWL, 0.8, 1.2),
        # two colours of mana
        ("Arcane Omens", LIMITED, 1.0, 1.4),
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_the_cards_an_opponent_loses(name, board, low, high):
    assert low < _lost(name, board).theirs < high
    assert not _lost(name, board).left


def test_a_hand_made_good_is_no_loss():
    lost = _lost("Chaos Balor")
    assert not lost.theirs
    assert di.MADE_GOOD in lost.left


def test_a_die_less_the_hand_is_no_reading():
    assert _gained("The Deck of Many Things") == 0
    assert _lost("The Deck of Many Things").yours == 0


@pytest.mark.parametrize("name", ["Tidehollow Sculler", "Mesmeric Fiend"])
# CR 400.3: a card goes to its owner's hand
def test_a_card_taken_and_returned_is_never_yours(name):
    assert _gained(name) == 0
    # .73 a copy as it comes x the .56 of the rounds left that it stays away
    assert 0.36 < _lost(name).theirs < 0.46


def test_a_count_that_is_held_is_read_and_one_that_is_not_is_a_power():
    asked = {
        name: {link.threshold for link in draws.card_draw_links(test_card(name))}
        for name in ("Gaea's Courser", "Accumulate Wisdom")
    }
    assert ("graveyard:yours:creature", 3) in asked["Gaea's Courser"] or (
        "buried:Creature",
        3,
    ) in asked["Gaea's Courser"]
    assert ("", 3) in asked["Accumulate Wisdom"]


def test_a_spells_discard_price_is_a_card_of_yours():
    assert 0.5 < _lost("Ruthless Disposal").yours < 0.75


@pytest.mark.parametrize(
    "name",
    [
        "Miasma Demon",  # any number of cards
        "Nahiri's Wrath",  # X cards
    ],
)
# invariant: the new price link stays off a price that is X or any number
def test_a_price_you_choose_is_not_read_as_paid(name):
    assert _lost(name).yours == 0


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # "a card or {5}": the spell is read at its one mana, so the card pays: .782 x .95
        ("Lightning Axe", 0.67, 0.82),
        # "a card or 3 life": one of the two is paid, and the life costs less
        ("Bitter Triumph", 0.0, 0.0),
    ],
)
def test_a_price_that_is_one_of_two_is_paid_once(name, low, high):
    (link,) = [x for x in draws.card_draw_links(test_card(name)) if x.option]
    assert link.option.printed == 2
    assert low <= _lost(name).yours <= high


def test_a_granted_draw_is_its_targets_controllers():
    whose = {
        name: {
            link.whose
            for link in draws.card_draw_links(test_card(name))
            if link.delivery == "granted:triggered"
        }
        for name in ("Rabid Attack", "Fall of Gil-galad")
    }
    assert whose["Rabid Attack"] == {"yours"}
    assert "each" not in whose["Fall of Gil-galad"]


# invariant: names the snapshot's scan reads as literals, for the tables above
def test_the_cards_are_the_snapshots():
    for name in (
        "River Herald Scout",
        "Aclazotz, Deepest Betrayal // Temple of the Dead",
        "Blex, Vexing Pest // Search for Blex",
        "Chaos Balor",
        "Gaea's Courser",
        "See the Truth",
        "Seven of Nine, Unassimilated",
        "Steamcore Scholar",
        "The Deck of Many Things",
        "The Death of Gwen Stacy",
        "Traumatic Revelation",
        "Refurbished Familiar",
        "Thought-Stalker Warlock",
        "Pelakka Predation // Pelakka Caverns",
        "Rush of Dread",
        "Arcane Omens",
        "Ruthless Disposal",
    ):
        assert test_card(name)["name"] == name
