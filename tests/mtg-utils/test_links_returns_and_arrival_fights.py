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


def test_its_haste_is_that_attack_and_no_second_figure():
    assert bi.boosted(test_card("Emperor of Bones"), LIMITED).life == 0
    # a put another row reads keeps its haste as it was
    assert bi.boosted(test_card("Swift Warkite"), LIMITED).life > 0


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


# invariant: the two rows read their own shapes; a put a view holds keeps its round
@pytest.mark.parametrize(
    ("name", "low", "high"),
    [("Whip of Erebos", 1.02, 1.04), ("Swift Warkite", 1.86, 1.88)],
)
def test_a_put_from_your_graveyard_keeps_its_whole_round(name, low, high):
    card = test_card(name)
    assert all(ar.one_turn_return(put, card) is None for put in ar.counted_links(card))
    assert low < arb.arrivals(card, LIMITED).presence.value < high
