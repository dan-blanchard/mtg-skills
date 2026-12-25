"""An instruction done once for each of the objects the one before acted on, the Role
and the token of its controller it makes (``_card_ir/oracle/oracle_effect``: ``sequence``,
``token``)."""

import json

import pytest

from mtg_utils._card_ir import oracle
from mtg_utils._card_ir.oracle import read_own_words
from mtg_utils._card_ir.oracle.context import ParseContext
from mtg_utils._card_ir.oracle.oracle_effect import sequence
from mtg_utils._card_ir.trees import corrected_record
from mtg_utils.testkit import test_phase_records

PARENT = {"type": "ParentTarget"}
AS_MANY = {"type": "Ref", "qty": {"type": "TrackedSetSize"}}


def _second(name: str, held: str) -> dict:
    """The body behind the first of the card's ability, once our parser has read it."""
    (rec,) = test_phase_records(name)
    made = read_own_words(rec)
    assert made is not rec
    first = made[held][0]
    body = first.get("execute") or first
    return body["sub_ability"]


def test_become_brutes_gives_each_creature_a_role():
    body = _second("Become Brutes", "abilities")
    assert (body["repeat_for"], body["repeat_timing"]) == (
        AS_MANY,
        "SimultaneousInstances",
    )
    role = body["effect"]
    assert (role["name"], role["types"]) == (
        "Monster Role",
        ["Enchantment", "Aura", "Role"],
    )
    assert role["attach_to"] == PARENT


def test_the_role_our_parser_writes_gets_its_text():
    (rec,) = test_phase_records("Become Brutes")
    role = corrected_record(rec)["abilities"][0]["sub_ability"]["effect"]
    (rage,) = test_phase_records("Monstrous Rage")
    phases = corrected_record(rage)["abilities"][0]["sub_ability"]["effect"]
    assert role["static_abilities"] == phases["static_abilities"]
    assert "Trample" in json.dumps(role["static_abilities"])


def test_soul_of_emancipation_gives_each_controller_an_angel():
    body = _second("Soul of Emancipation", "triggers")
    assert body["repeat_for"] == AS_MANY
    assert body["effect"]["name"] == "Angel"
    assert body["effect"]["owner"] == {"type": "ParentTargetController"}


def test_bounding_felidar_gains_life_for_each_of_those_creatures():
    body = _second("Bounding Felidar", "triggers")
    assert body["effect"]["type"] == "GainLife"
    assert body["effect"]["amount"] == AS_MANY
    assert body.get("repeat_for") is None


TWO = "Tap two target creatures. "


def _reads(words: str) -> bool:
    """Whether the last sentence of ``words`` is read behind the first."""
    first, _, second = words.partition(". ")
    front = sequence.sentence(ParseContext(), f"{first}.")
    assert front is not None
    return sequence.sentence(front.after, second) is not None


@pytest.mark.parametrize(
    ("near", "read"),
    [
        # one object is no "those", and a kind they were not called by
        (
            "Tap target creature. For each of those creatures, draw a card.",
            TWO + "For each of those creatures, draw a card.",
        ),
        (
            TWO + "For each of those artifacts, draw a card.",
            TWO + "For each of those permanents, draw a card.",
        ),
        # which of them is not told
        (
            TWO + "For each of the other creatures, draw a card.",
            TWO + "For each of those creatures, draw a card.",
        ),
        (
            TWO + "For each of those creatures that died this turn, draw a card.",
            TWO + "Draw a card for each of those creatures.",
        ),
        # a choice of its own for each, and two instructions under one head
        (
            TWO + "For each of those creatures, tap target land.",
            TWO + "For each of those creatures, you may draw a card.",
        ),
        (
            TWO + "For each of those creatures, draw a card and you gain 1 life.",
            TWO + "For each of those creatures, you gain 1 life.",
        ),
        # whose "its" is, and a Role nobody names
        (
            "Draw a card. Its controller creates a Treasure token.",
            "Destroy target land. Its controller creates a Treasure token.",
        ),
        (
            TWO + "Create a Monster Role token attached to it.",
            TWO + "For each of those creatures, create a Monster Role token attached "
            "to it.",
        ),
        (
            "Tap target creature. Create a Mighty Role token attached to it.",
            "Tap target creature. Create a Wicked Role token attached to it.",
        ),
    ],
)
def test_a_near_sentence_is_refused(near, read):
    assert _reads(read)
    assert not _reads(near)


# invariant: what no rule of ours may write
@pytest.mark.parametrize(
    "name",
    [
        "Reckless Crew",  # "you may attach an Equipment you control to it"
        "Suspend Aggression",  # "its owner may play it until ..."
        "Kaboom!",  # three instructions for each target
        "Hollow Marauder",  # "those opponents who didn't discard a card with ..."
    ],
)
def test_what_is_done_for_each_and_not_read_whole_is_left(name):
    for rec in test_phase_records(name):
        assert read_own_words(rec) is rec


# invariant: a canary on phase's own record
@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    "name", ["Become Brutes", "Bounding Felidar", "Soul of Emancipation"]
)
def test_parked_for_each_canary(name):
    assert "Unimplemented" in json.dumps(test_phase_records(name))


def test_the_objects_of_an_instruction_are_several():
    """What "those creatures" stand for: the filter of a group, phase's word for what
    was chosen, nothing for one."""
    several = oracle.context.ParseContext().having_done
    group = {"type": "Typed", "type_filters": ["Creature"], "controller": "You"}
    each = {"effect": {"type": "PutCounterAll", "target": group}}
    assert several(each).several.node == group
    one = {"effect": {"type": "Destroy", "target": group}}
    assert several(one).several is None
    two = {**one, "multi_target": {"min": 2, "max": {"type": "Fixed", "value": 2}}}
    assert several(two).several.node == PARENT


ONE = "~ deals 1 damage to target creature"


# invariant: it was refused already, and no test told when the refusal was taken out
@pytest.mark.parametrize(
    ("hits", "read"),
    [
        (ONE, True),
        # of two bodies the number would stand on the first alone
        (f"{ONE} and each other creature that shares a color with it", False),
    ],
)
def test_a_pair_is_not_multiplied(hits, read):
    said = sequence.sentence(ParseContext(), f"{hits} for each card in your hand.")
    assert (said is not None) == read
    assert sequence.sentence(ParseContext(), f"{hits}.") is not None
