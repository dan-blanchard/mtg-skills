"""A bestowed casting beside the creature's, and a loss of power on a creature of
theirs (batch B4c; rows B4.7 and B4.8 of ``data/quick_pass.json``), on real cards."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import families
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links import trick_impact as tr
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils.testkit import test_card as real_card


def _part(name, board=LIMITED, at=0):
    card = real_card(name)
    return bi.link_boosted(card_boost_links(card)[at], card, board)


@pytest.mark.parametrize(
    ("name", "cost"),
    [
        ("Mogis's Warhound", 3),
        ("Hopeful Eidolon", 4),
        ("Chromanticore", 7),
        ("Fear of Falling", None),
    ],
)
def test_the_bestow_cost(name, cost):
    assert bi.bestow_cost(real_card(name)) == cost


def test_a_bestowed_casting_adds_what_it_is_worth_above_the_creature():
    # Chromanticore on own turn 5: the creature 24.4; +4/+4 with its five keywords on
    # the average creature and the body once that is gone 25.7: 1.3 above
    limited, brawl = _part("Chromanticore"), _part("Chromanticore", BRAWL)
    assert 0.32 < limited.value < 0.40
    assert 0.24 < brawl.value < 0.31
    assert limited.status == qp.QUICK


def test_the_creature_is_the_floor():
    # Mogis's Warhound on own turn 5: the creature 11.7; +2/+2 on another and the body
    # once that is gone 9.4: never a loss, and the word is a zero answer
    for board in (LIMITED, BRAWL):
        part = _part("Mogis's Warhound", board)
        assert (part.value, part.word) == (0, bi.BESTOWED_NO_MORE)
        assert _part("Hopeful Eidolon", board).value < 0.001
    assert bi.BESTOWED_NO_MORE in ac.ZERO_ANSWERS


# invariant: a cost no mana pays is no cast, whatever a boost is worth
def test_a_bestow_cost_no_mana_pays_adds_nothing(monkeypatch):
    monkeypatch.setattr(bi, "bestow_cost", lambda _card: 40)
    assert _part("Chromanticore").word == bi.BESTOWED_NO_MORE


def test_the_castings_of_one_turn():
    card = real_card("Mogis's Warhound")
    statics = bi._bearer_statics(card)
    on = {t: (a, b) for t, a, b in bi._castings(card, LIMITED, statics)}
    creature, bestowed = on[5]
    assert 11.4 < creature < 12.0
    assert 9.1 < bestowed < 9.7
    assert on[3][0] > on[3][1]  # early, a body of its own is worth more


def test_a_loss_of_power_on_their_side():
    # Downsize, -4/-0 on one creature of theirs until end of turn: under a round's
    # whole rent; Fear of Falling, -2/-0 a round at each attack: 0.388 attacks x 0.88
    # x 0.78 by hand 0.27
    assert 0.24 < _part("Fear of Falling").value < 0.30
    assert 0.15 < _part("Fear of Falling", BRAWL).value < 0.26
    assert 0.25 < _part("Downsize").value < 0.36


def test_a_weaker_creature_is_worth_less_the_more_it_loses():
    # their side's points of power on own turn 5, .55 and .96 for a flier's, the bent
    # ones .25 more: -2/-0 takes about 1.06
    assert 1.0 < bi._weaker(5, 2) < 1.12
    assert bi._weaker(5, 1) < bi._weaker(5, 2) < bi._weaker(5, 4)
    assert bi._weaker(5, 40) == bi._weaker(5, 8)  # no more than its power
    assert bi._weaker(2, 2) >= 0


def test_the_family_reads_a_shrink_once():
    card = real_card("Downsize")
    link = card_boost_links(card)[0]
    assert bi.shrinks(link)
    assert not tr.one_turn(link)
    value = families._boost_value(card, link, "yours", LIMITED, lambda _n: None)
    assert value == bi.link_boosted(link, card, LIMITED).value


def test_the_removal_number_keeps_its_creature():
    # Dwindle: -6/-0, destroyed when it blocks: the creature is the removal number's
    part = _part("Dwindle")
    assert (part.value, part.word) == (0, bi.HOST_REMOVED)
    assert part.word in ac.ZERO_ANSWERS
    # a loss of toughness was and stays the removal number's
    assert not any(bi.shrinks(lk) for lk in card_boost_links(real_card("Dead Weight")))


def test_an_aura_that_removes_nothing_is_no_zero_answer():
    # Chant of the Skifsang, -13/-0: no ability of its own takes the creature away
    assert _part("Chant of the Skifsang").word != bi.HOST_REMOVED


def test_a_shrink_of_all_theirs_reads_every_creature_they_have():
    # the machinery, on Downsize's link: more than one creature of theirs on average
    card = real_card("Downsize")
    one = card_boost_links(card)[0]
    group = replace(one, who=bi.GROUP, targeted=False)
    each = bi.link_boosted(group, card, LIMITED).value
    assert 1.5 < each / bi.link_boosted(one, card, LIMITED).value < 4


def test_a_condition_no_file_answers_stays_unread():
    # Unnerving Assault's -1/-0 "if {U} was spent" keeps its word
    card = real_card("Unnerving Assault")
    parts = [
        bi.link_boosted(lk, card, LIMITED)
        for lk in card_boost_links(card)
        if bi.shrinks(lk)
    ]
    assert [p.word for p in parts] == [bi.SHRINK_WORD]


def test_the_bestow_line_is_the_attached_lines():
    assert ac.KEYWORD_NO_VALUE[ac.norm("Bestow")] == "N11"


@pytest.mark.parametrize("name", ["Hopeful Eidolon", "Chromanticore"])
@pytest.mark.parametrize("board", [LIMITED, BRAWL], ids=["limited", "brawl"])
def test_a_bestow_card_is_covered_on_every_board(name, board):
    # G504 R3: the bestowed casting's 0 counts the unit, beside the granted lifelink's
    # own word, as a sized excess does
    rows = ac.classify(families.card_row(real_card(name), board))
    assert ac.card_class(rows) == "covered", [(r.cls, r.sub) for r in rows]
