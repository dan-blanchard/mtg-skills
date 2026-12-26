"""A permanent that leaves and comes back, and who reads the exile and the return; the
creature a card makes fight as it arrives; a creature returned for one turn (ADR-0070,
"an X at a planeswalker, a permanent that leaves and comes back, small carriers, and
creatures that fight as they arrive")."""

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import arrivals_impact as ar
from mtg_utils._analysis.links import arriving_bodies as arb
from mtg_utils._analysis.links import blink_impact as bk
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links.families import card_row
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils.testkit import test_card


def _lines(card):
    return ac.classify(card_row(card, LIMITED))


def _silent(card):
    return {name for line in _lines(card) for name in line.silent}


# ── a permanent that leaves and comes back ────────────────────────────────────


@pytest.mark.parametrize(
    "card",
    [
        test_card("Don & Leo, Problem Solvers"),
        test_card("The Mighty Thor, Jane Foster"),
        test_card("Conciliator's Duelist"),
        test_card("Twining Twins // Swift Spiral"),
        test_card("Explosive Getaway"),
    ],
    ids=lambda c: c["name"],
)
def test_the_learned_event_names_the_exile_and_the_return(card):
    lines = [line for line in _lines(card) if "re-entered" in line.kinds]
    assert len(lines) == 1
    assert not lines[0].silent
    # the events the kind learns by are the count's own, as before
    got = bk.permanents_reentered(card, LIMITED)
    assert got.yours + got.aimed > 0


def test_another_cards_return_on_the_same_line_stays_silent():
    # "Put all creature cards from all graveyards onto the battlefield under your
    # control. Exile this Saga, then return it to the battlefield": its own return is
    # the learned event, the graveyards' are arrivals nobody sizes
    lines = _lines(test_card("Sheoldred // The True Scriptures"))
    (last,) = [line for line in lines if "re-entered" in line.kinds and line.silent]
    assert last.silent == ("ChangeZone/Battlefield/others",)


# invariant: the kind answers on its own line alone; these have no such line
@pytest.mark.parametrize("name", ["Emperor of Bones", "Come Back Wrong"])
def test_a_card_from_a_graveyard_is_no_permanent_that_comes_back(name):
    assert all("re-entered" not in line.kinds for line in _lines(test_card(name)))


# ── what the token's body reads, and the zeros that are right ─────────────────


# invariant: the body with the figure reads the keywords the next sentence gives it
def test_a_tokens_own_keywords_are_its_bodys():
    row = card_row(test_card("Dragonbroods' Relic"), LIMITED)
    (body,) = [
        lk for u in row["units"] for lk in u["links"] if lk["family"] == "token body"
    ]
    assert body["state"] == "sized"
    assert body["folds"] == ["GenericEffect/AddKeyword"]
    assert not _silent(test_card("Dragonbroods' Relic"))


# invariant: the card's own end is a right zero, and no answer for what comes with it
def test_a_plans_own_end_leaves_its_payoff_open():
    end = _lines(test_card("Death to Our Enemies"))[1]
    assert end.cls == ac.Z
    assert ac.ITS_OWN_END in end.sub


# ── a creature card back for one turn ─────────────────────────────────────────


@pytest.mark.parametrize(
    ("board", "arrivals", "points"),
    [(LIMITED, (0.53, 0.58), (1.0, 1.12)), (BRAWL, (0.49, 0.56), (0.93, 1.05))],
    ids=["limited", "brawl"],
)
def test_the_creature_its_own_line_exiled_attacks_once(board, arrivals, points):
    # by hand: .82 adapts a copy, a creature card in either graveyard on .18 of turn 3,
    # .72 of turn 5 and .98 of turn 8 = .567 arrivals; half a round of the average
    # graveyard creature's 3.5 to 4 points = 1.08
    got = arb.arrivals(test_card("Emperor of Bones"), board)
    assert arrivals[0] < got.yours_creature.value < arrivals[1]
    assert points[0] < got.presence.value < points[1]
    assert got.presence.status == "quick pass"
    assert any("W8.1" in mark for mark in got.presence.why)


@pytest.mark.parametrize(
    "card",
    [
        test_card("Emperor of Bones"),
        test_card("Swift Warkite"),
        test_card("Push // Pull"),
    ],
    ids=lambda c: c["name"],
)
def test_its_haste_is_that_attack_and_no_second_figure(card):
    assert bi.boosted(card, LIMITED).life == 0


# invariant: haste for all your creatures is no put's own
def test_haste_for_all_your_creatures_keeps_its_figure():
    assert bi.boosted(test_card("Purphoros, Bronze-Blooded"), LIMITED).life > 0


def test_the_creature_card_just_killed_comes_back_for_no_attack():
    # no haste, and sacrificed at the end step of the turn it came on: it arrives as
    # often as the kill takes a card (a token is none), and its body gives nothing
    card = test_card("Come Back Wrong")
    got = arb.arrivals(card, LIMITED)
    assert 0.67 < got.yours_creature.value < 0.72
    assert got.presence.value == 0
    assert any("W8.2" in mark for mark in got.yours_creature.why)
    (put,) = ar.counted_links(card)
    assert arb.nothing_to_read(put, card)


@pytest.mark.parametrize("name", ["Emperor of Bones", "Come Back Wrong"])
def test_nothing_of_a_one_turn_return_stays_open(name):
    lines = _lines(test_card(name))
    assert not [line for line in lines if line.silent or line.owed]


# by hand: the arrivals a copy seen x half of what your average graveyard creature (for
# unearth the card itself) brings in a turn there, about 3.9 points of a whole round.
# With haste it attacks once and is gone before it could block (CR 302.6)
@pytest.mark.parametrize(
    ("card", "hand"),
    [
        (test_card("Random Encounter"), 1.376 * 3.86 / 2),
        (test_card("Push // Pull"), 1.055 * 3.86 / 2),
        (test_card("Sneak Attack"), 1.28),
        (test_card("Coalstoke Gearhulk"), 1.23),
        (test_card("Terminal Velocity"), 1.21),
        (test_card("Swift Warkite"), 0.484 * 3.87 / 2),
        (test_card("Whip of Erebos"), 0.51),
        (test_card("Molten Gatekeeper"), 0.99 / 2),
        # the haste stands in another sentence: on all your creatures for the turn, on
        # them for good, or on the card exiled this way
        (test_card("Push the Limit"), 1.204 / 2),
        (test_card("Purphoros, Bronze-Blooded"), 1.009 / 2),
        # it comes attacking (CR 508.4)
        (test_card("Arthur, Marigold Knight"), 1.766 / 2),
        # no haste, but an instant for the opponent's combat: it blocks (CR 509.1a)
        (test_card("Wake the Dead"), 5.165 / 2),
    ],
    ids=lambda x: x["name"] if isinstance(x, dict) else "",
)
def test_a_creature_there_for_one_turn_has_half_a_round(card, hand):
    got = arb.arrivals(card, LIMITED).presence
    assert got.value == pytest.approx(hand, rel=0.02)
    assert not {ar.HASTE, ar.LASTS} & set(got.why)


def test_with_no_attack_and_no_block_it_brings_nothing():
    # a sorcery that gives no haste, and the creature goes at that turn's end step
    card = test_card("Footsteps of the Goryo")
    got = arb.arrivals(card, LIMITED)
    assert got.yours_creature.value > 0 == got.presence.value
    assert not [line for line in _lines(card) if line.owed]


def test_haste_the_exiled_card_gets_is_read_off_its_own_sentence():
    # "You may put a creature card exiled this way onto the battlefield. It gains haste"
    card = test_card("Anzrag's Rampage")
    (put,) = [link for link in ar.counted_links(card) if link.lasts]
    assert "Haste" not in put.grants
    assert arb.one_turn_share(put, card) == 0.5
    # a sorcery with none, and a creature that stays
    (none,) = ar.counted_links(test_card("Footsteps of the Goryo"))
    assert arb.one_turn_share(none, test_card("Footsteps of the Goryo")) == 0
    (stays,) = ar.counted_links(test_card("Zombify"))
    assert arb.one_turn_share(stays, test_card("Zombify")) == 1


# invariant: a sentence the parse leaves unread may give the haste, so no zero is said
def test_an_unread_sentence_leaves_the_body_owed():
    # "It perpetually becomes an artifact creature ... and gains haste"
    card = test_card("Kavaron Consumed")
    (put,) = ar.counted_links(card)
    assert not arb.nothing_to_read(put, card)
