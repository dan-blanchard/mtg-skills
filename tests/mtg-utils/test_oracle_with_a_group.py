"""A target and the group it opens (``oracle_target.with_a_group``), and the X that was
paid: "~ deals X damage to target creature and each other creature that shares a color
with it"."""

import json

import pytest

from mtg_utils._card_ir.oracle import read_own_words
from mtg_utils._card_ir.oracle.context import PARENT, ParseContext
from mtg_utils._card_ir.oracle.oracle_effect.sequence import sentence
from mtg_utils._card_ir.oracle.oracle_nom import ABILITY_WORD
from mtg_utils._card_ir.oracle.walk import links
from mtg_utils.testkit import test_phase_records

X = {"type": "Ref", "qty": {"type": "Variable", "name": "X"}}
BRIGHTFLAME = "target creature and each other creature that shares a color with it"


def _chain(name: str) -> list[dict]:
    (rec,) = test_phase_records(name)
    return [*links(rec["abilities"][-1])]


def _others(quality: str) -> list[dict]:
    """The group's properties, in the order of their names."""
    return [
        {"type": "DistinctFrom", "reference": PARENT},
        {"type": "SharesQuality", "quality": quality, "reference": PARENT},
    ]


def _properties(effect: dict) -> list[dict]:
    return sorted(effect["target"]["properties"], key=lambda held: held["type"])


# invariant: the pair is the one phase writes where it reads the sentence itself
@pytest.mark.parametrize(
    ("name", "quality", "words"),
    [
        ("Cleansing Beam", "Color", "~ deals 2 damage to " + BRIGHTFLAME),
        ("Wojek Embermage", "Color", "~ deals 1 damage to " + BRIGHTFLAME),
        (
            "Coward // Killer",
            "CreatureType",
            "~ deals 3 damage to " + BRIGHTFLAME.replace("a color", "a creature type"),
        ),
    ],
)
def test_the_target_and_its_group_are_two_bodies(name, quality, words):
    typed = next(
        [*links(ability)]
        for rec in test_phase_records(name)
        for ability in rec["abilities"]
        if ability["effect"]["type"] == "DealDamage"
    )
    one, rest = (c.body.effect for c in sentence(ParseContext(), words + ".").clauses)
    assert one["amount"] == typed[0]["effect"]["amount"]
    assert one["target"]["type_filters"] == typed[0]["effect"]["target"]["type_filters"]
    assert rest["type"] == typed[1]["effect"]["type"] == "DamageAll"
    assert _properties(rest) == _properties(typed[1]["effect"]) == _others(quality)


def test_brightflame_hits_its_target_and_those_that_share_a_color():
    (before,) = test_phase_records("Brightflame")
    assert _chain("Brightflame")[0]["effect"]["type"] == "Unimplemented"
    one, rest, gain = links(read_own_words(before)["abilities"][0])
    assert one["effect"]["type"] == "DealDamage"
    assert one["effect"]["amount"] == rest["effect"]["amount"] == X
    assert one["effect"]["target"]["type_filters"] == ["Creature"]
    assert one["effect"]["target"]["properties"] == []
    assert rest["effect"]["type"] == "DamageAll"
    assert _properties(rest["effect"]) == _others("Color")
    assert gain == _chain("Brightflame")[1]


# invariant: what no rule of ours may read
@pytest.mark.parametrize(
    "now",
    [
        "target creature and each creature that shares a color with it",
        "target creature and each other creature that shares a name with it",
        "target creature and up to one other target creature",
        "target creature and each creature you control",
        "two target creatures and each other creature that shares a color with it",
        "target creature and each other creature that shares a color with ~",
    ],
)
def test_a_near_sentence_is_left(now):
    (rec,) = test_phase_records("Brightflame")
    text = json.dumps(rec, ensure_ascii=False)
    assert text.count(BRIGHTFLAME) > 1
    near = json.loads(text.replace(BRIGHTFLAME, now))
    assert read_own_words(near) == near


def test_a_card_type_is_shared_as_a_color_is():
    (rec,) = test_phase_records("Brightflame")
    text = json.dumps(rec, ensure_ascii=False)
    words = BRIGHTFLAME.replace("a color", "a card type")
    read = json.dumps(read_own_words(json.loads(text.replace(BRIGHTFLAME, words))))
    as_printed = json.dumps(read_own_words(json.loads(text)))
    color, card_type = '"quality": "Color"', '"quality": "CardType"'
    assert as_printed.count(color) == read.count(card_type) > 0


# ── The X that was paid ──────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("was", "now"),
    [
        # the words say what else X is (CR 107.3a), as on Bargaining Table
        ("You gain life", "X is the number of cards in your hand. You gain life"),
        # no {X} was paid
        ('"X", "Red"', '"Red", "Red"'),
    ],
)
def test_an_x_that_was_not_paid_is_no_amount(was, now):
    (rec,) = test_phase_records("Brightflame")
    text = json.dumps(rec, ensure_ascii=False)
    assert was in text
    near = json.loads(text.replace(was, now))
    assert read_own_words(near) == near


def test_the_x_of_a_boost_is_not_read():
    """Phase writes that one in two forms of its own: Howl from Beyond, Kessig Wolf
    Run."""
    paid = ParseContext(paid_x=True)
    assert sentence(paid, "Target creature gets +X/+0 until end of turn.") is None
    assert sentence(paid, "~ deals X damage to target creature.") is not None
    assert sentence(ParseContext(), "~ deals X damage to target creature.") is None


def test_an_ability_word_says_nothing():
    """CR 207.2c. "Exhaust" and "Boast" are keywords, and say something."""
    assert ABILITY_WORD.run("Will of the council — Draw")[1] == "Draw"
    assert ABILITY_WORD.run("Radiance — Destroy")[1] == "Destroy"
    assert ABILITY_WORD.run("Boast — {1}: Draw") is None
