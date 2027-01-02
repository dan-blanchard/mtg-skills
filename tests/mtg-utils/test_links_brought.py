"""What a card brings (batch B4 of the road to 90%): an Equipment's first creature, an
Equipment token, a Role, a Mutagen: hand figures by
``impact/growth-and-brought/planner/hand.py`` (the pinned files and the board's curves,
times the general share a card's effect is delivered), on real cards."""

from __future__ import annotations

import hashlib
from dataclasses import replace
from pathlib import Path

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.impact import BOARDS

LIMITED, BRAWL = BOARDS["limited"], BOARDS["brawl"]
RULE_TOKENS = Path(qp.__file__).parents[2] / "data" / "rule_tokens.json"
RULE_TOKENS_SHA256 = "93f02c402557fdd5bbdb221be8e0f3a860ea6315a9a476eb3a080b7aa42882e5"


def _near(value: float, hand: float) -> bool:
    return hand * 0.98 < value < hand * 1.02


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # a 0/0 Germ, +1/+1: the whole 1/1 is the Equipment's (shapes-4), as below
        ("Flayer Husk", 5.528, 6.230),  # the step on the same creature, 2026-12-25
        (
            "Batterskull",
            8.249,
            7.695,  # the step on the same creature, 2026-12-25
        ),  # a 0/0 Germ, +4/+4, vigilance, lifelink; the step on the same creature, 2026-12-25
        (
            "Iron Hills Blacksmith",
            0.784,
            0.474,  # the step on the same creature, 2026-12-25
        ),  # an Axe token, +1/+0; the step on the same creature, 2026-12-25
        (
            "Charmed Clothier",
            1.08,
            0.601,  # the step on the same creature, 2026-12-25
        ),  # a Royal Role on another creature; the step on the same creature, 2026-12-25
        (
            "Michelangelo, Weirdness to 11",
            0.972,
            0.862,  # the step on the same creature, 2026-12-25
        ),  # a Mutagen; the step on the same creature, 2026-12-25
    ],
)
def test_what_a_card_brings_reads_its_hand_figure(name, limited, brawl):
    card = testkit.test_card(name)
    for board, hand in ((LIMITED, limited), (BRAWL, brawl)):
        got = bi.boosted(card, board)
        assert _near(got.yours, hand), (name, got.yours)
        assert got.status == qp.QUICK


# invariant: a plain Equipment (Bonesplitter) keeps its stated figure
def test_an_equipment_that_brings_nothing_does_not_move():
    got = bi.boosted(testkit.test_card("Bonesplitter"), LIMITED)
    assert _near(
        got.yours, 1.320
    )  # own-turns  ; the step on the same creature, 2026-12-25
    assert got.status == bi.STATED


def test_the_first_equip_is_not_asked_of_one_that_comes_attached():
    # Flayer Husk's equip {2}: paid once its Germ is gone, never on its arrival
    # (planner/asked.py: 0.4597 by hand; 1.1107 with the first one paid)
    husk = bi.boosted(testkit.test_card("Flayer Husk"), LIMITED)
    assert 0.43 < abs(husk.asked) < 0.49


def test_the_facts_of_a_made_bearer_and_of_a_token():
    def first(name):
        links = bo.card_boost_links(testkit.test_card(name))
        return [lk.first_bearer for lk in links if lk.first_bearer]

    assert first("Flayer Husk") == [(0, 0)]
    assert first("Cryptic Coat") == [(2, 2)]  # cloaked: a face-down 2/2
    assert first("Bonesplitter") == []
    (axe,) = [
        lk
        for lk in bo.card_boost_links(testkit.test_card("Iron Hills Blacksmith"))
        if lk.token
    ]
    assert (axe.token, axe.power, axe.toughness) == ("Equipment", 1, 0)
    assert (axe.token_equip, axe.token_attached) == (2, False)


# invariant: Cursed Courtier's Cursed Role (CR 111.10j) is the shrinks' half
def test_the_protection_grants_still_leave_a_brought_bearer():
    # invariant: the protection family's test of the bearer is unchanged
    card = testkit.test_card("Batterskull")
    static = next(lk for lk in bo.card_boost_links(card) if lk.verb == "Continuous")
    assert bi.bearer_word(static, card) == bi.OWN_BEARER
    assert bi.bearer_word(static, card, first=True) == ""


def test_each_rule_token_row_is_a_rule():
    rows = bo.rule_tokens()
    assert {n for n, r in rows.items() if "power" in r} == {
        "Monster Role",
        "Royal Role",
        "Sorcerer Role",
        "Wicked Role",
        "Young Hero Role",
        "Mutagen",
        "Map",
    }
    assert all(r["rule"].startswith("CR 111.10") for r in rows.values())
    for row in rows.values():
        assert set(row.get("keywords", ())) <= set(bp.KEYWORD_COLUMNS)


def test_the_rule_tokens_file_is_pinned():
    assert hashlib.sha256(RULE_TOKENS.read_bytes()).hexdigest() == RULE_TOKENS_SHA256


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        (
            "Curse of the Werefox",
            1.910,
            1.129,  # the step on the same creature, 2026-12-25
        ),  # a Monster Role: +1/+1 and trample; the step on the same creature, 2026-12-25
        (
            "Faunsbane Troll",
            # until its own line gives the Role up, by that line's logged uses
            # (1.81 for the whole stay; on Brawl nobody counted them)
            0.424,
            1.39,  # the step on the same creature, 2026-12-25
        ),  # nothing without the trample; the step on the same creature, 2026-12-25
        (
            "Cori-Steel Cutter",
            2.579,  # the step on the same creature, 2026-12-25
            1.839,  # the step on the same creature, 2026-12-25
        ),  # its Monk comes at a flurry, not on arrival
        # its Elf is paid for: a plain Equipment; its reach .455 a turn on the body +1/+2
        # leaves x 3.01 turns x .95 = 1.3 beside the boost (row R2B.reach.p1)
        ("Elven Bow", 3.500, 2.806),  # the step on the same creature, 2026-12-25
        (
            "Valkyrie's Sword",
            2.285,
            1.593,  # the step on the same creature, 2026-12-25
        ),  # its Angel is paid for; the step on the same creature, 2026-12-25
        (
            "U.S.Agent, John Walker",
            2.10,
            1.48,  # the step on the same creature, 2026-12-25
        ),  # a Shield token on its maker; the step on the same creature, 2026-12-25
    ],
)
def test_the_reviewed_cards_read_their_hand_figure(name, limited, brawl):
    card = testkit.test_card(name)
    for board, hand in ((LIMITED, limited), (BRAWL, brawl)):
        got = bi.boosted(card, board)
        assert _near(got.yours, hand), (name, got.yours)


@pytest.mark.parametrize(
    ("name", "asked"),
    [
        ("Elven Bow", 1.666),  # the first equip is asked: its creature was paid for
        ("U.S.Agent, John Walker", 0.3065),  # the Shield comes attached
    ],
)
def test_the_equips_mana_beside(name, asked):
    got = bi.boosted(testkit.test_card(name), LIMITED)
    assert asked * 0.98 < abs(got.asked) < asked * 1.02, got.asked


# invariant: the Witch reads no Role on itself, as on the base
def test_a_role_on_each_rat_is_the_rat_it_makes():
    # {3}{B}{B}: .75 casts, 1.94 Rats out as her trigger resolves (counted), a point on
    # each for its turns (one Rat alone: 1.1 to 1.7): 1.9 to 2.9
    card = testkit.test_card("Twisted Sewer-Witch")
    got = bi.boosted(card, LIMITED)
    assert 1.9 < got.yours < 2.9
    assert bo.TOKEN_WORD not in got.words


# invariant: a token raising nothing stays a token's unread text, as on the base
def test_an_equipment_token_that_raises_nothing_stays_a_tokens_text():
    got = bi.boosted(testkit.test_card("Toggo, Goblin Weaponsmith"), LIMITED)
    assert got.yours == 0
    assert bo.TOKEN_WORD in got.words
    assert bi.NO_GAIN not in got.words


def test_a_conditional_maker_of_a_token_reads_the_condition_value():
    # no played card makes one of these tokens under a condition: the mechanics on
    # U.S.Agent's own link
    card = testkit.test_card("U.S.Agent, John Walker")
    (token,) = [lk for lk in bo.card_boost_links(card) if lk.token]
    part = bi.link_boosted(replace(token, conditional=True), card, LIMITED)
    # road-boost-conditions: a token made under a condition reads .7 of the token made
    whole = bi.link_boosted(replace(token, conditional=False), card, LIMITED)
    assert part.value == pytest.approx(0.7 * whole.value)
    assert part.status == "quick pass"
