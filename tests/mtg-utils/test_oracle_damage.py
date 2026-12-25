"""Damage by what deals it, how much and to whom (``_card_ir/oracle/oracle_effect``:
``imperative.damage``)."""

import json

import pytest

from mtg_utils._card_ir.oracle import read_own_words
from mtg_utils._card_ir.oracle.context import ParseContext, of_trigger
from mtg_utils._card_ir.oracle.oracle_effect import sequence
from mtg_utils.testkit import test_phase_records

PLAYER = {"type": "Player"}
WALKER = {"type": "Typed", "type_filters": ["Planeswalker"]}


def test_deathforge_shaman_deals_twice_its_kicks():
    (rec,) = test_phase_records("Deathforge Shaman")
    made = read_own_words(rec)
    body = made["triggers"][0]["execute"]
    kicks = {"type": "Ref", "qty": {"type": "KickerCount"}}
    assert body["effect"]["amount"] == {"type": "Multiply", "factor": 2, "inner": kicks}
    player, walker = body["effect"]["target"]["filters"]
    assert player == PLAYER
    assert walker.items() >= WALKER.items()
    assert body["declares_chosen_group"] is not None
    assert "damage_source" not in body["effect"]  # the card itself


#: "Whenever a creature you control enters, ..."
ENTERS = {
    "mode": "ChangesZone",
    "valid_card": {"type": "Typed", "type_filters": ["Creature"], "controller": "You"},
    "destination": "Battlefield",
}


def _source(words: str, trig: dict | None = None) -> object:
    """What the last clause of ``words`` says deals the damage, ``False`` where a
    sentence is not read."""
    ctx, body = of_trigger(trig), None
    for said in words.split(". "):
        read = sequence.sentence(ctx, f"{said.rstrip('.')}.")
        if read is None:
            return False
        ctx, body = read.after, read.clauses[-1].body
    assert body is not None
    return body.effect.get("damage_source")


@pytest.mark.parametrize(
    ("words", "trig", "source"),
    [
        ("~ deals 2 damage to any target.", None, None),
        ("Untap target creature. It deals 2 damage to any target.", None, "Target"),
        (
            "Untap target creature. That creature deals damage equal to its power to you.",
            None,
            "Target",
        ),
        ("Untap target creature. It deals 2 damage to each creature.", None, "Target"),
        ("It deals 2 damage to any target.", ENTERS, "TriggeringSource"),
        ("You may have it deal 2 damage to you.", ENTERS, "TriggeringSource"),
        # a kind it was not called by, two it may be, and what an Aura is on
        ("Untap target creature. That artifact deals 2 damage to you.", None, False),
        (
            "Untap up to two target creatures. It deals 2 damage to any target.",
            None,
            False,
        ),
        ("Enchanted creature deals 2 damage to any target.", None, False),
        # its verb is the wrong one, and the words name no amount
        ("It deal 2 damage to any target.", ENTERS, False),
        ("You may have it deals 2 damage to you.", ENTERS, False),
        ("It deals damage to any target.", ENTERS, False),
    ],
)
def test_what_deals_the_damage(words, trig, source):
    assert _source(words, trig) == source


@pytest.mark.parametrize(
    ("near", "read"),
    [
        # another spell's kicks, and what is no count of kicks
        (
            "~ deals damage to you equal to the number of times that spell was kicked.",
            "~ deals damage to you equal to the number of times it was kicked.",
        ),
        (
            "~ deals damage to any target equal to the number of times ~ was cast.",
            "~ deals damage to any target equal to the number of times ~ was kicked.",
        ),
        # one of two it may hit, and a pair the words do not make
        (
            "~ deals 2 damage to target opponent or creature.",
            "~ deals 2 damage to target opponent or planeswalker.",
        ),
        (
            "~ deals 2 damage to target player and planeswalker.",
            "~ deals 2 damage to target player or planeswalker.",
        ),
    ],
)
def test_a_near_sentence_is_refused(near, read):
    assert sequence.sentence(ParseContext(), read) is not None
    assert sequence.sentence(ParseContext(), near) is None


# invariant: "that player" behind the damage is the one chosen for it, not the event's
def test_a_player_chosen_for_the_damage_is_that_player():
    drawn = {"mode": "Phase", "phase": "Upkeep", "valid_target": PLAYER}
    ctx = of_trigger(drawn)
    assert ctx.player == {"type": "ScopedPlayer"}
    read = sequence.sentence(ctx, "~ deals 1 damage to target opponent.")
    assert read is not None
    assert read.after.player is None
    assert read.after.chose
    again = "~ deals 1 damage to target player."
    assert sequence.sentence(read.after, again) is None


# invariant: what no rule of ours may write
@pytest.mark.parametrize(
    "name",
    [
        "Rumbling Aftershocks",  # the kicks of the spell that was cast
        "Laccolith Rig",  # phase has no word for a blocked creature that deals damage
        "Widespread Brutality",  # nor for the Army an instruction amassed
        "Goblin Tinkerer",  # phase loses the source, on this one card of the pattern
        "Crush Underfoot",  # phase loses the source and the second target
        "Spirit Flare",
        "Dead Reckoning",  # phase loses the second target
    ],
)
def test_a_card_that_waits_is_left(name):
    for rec in test_phase_records(name):
        assert read_own_words(rec) is rec


# invariant: a canary on phase's own record
@pytest.mark.retirement_canary
def test_parked_times_kicked_canary():
    assert "Unimplemented" in json.dumps(test_phase_records("Deathforge Shaman"))
