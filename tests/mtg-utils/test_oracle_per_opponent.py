"""One target of each opponent, or of each player (``oracle_effect/sequence``'s head and
``imperative.for_each``): "for each player, choose target permanent that player controls"."""

import json

import pytest

from mtg_utils._card_ir.oracle import read_own_words
from mtg_utils._card_ir.oracle.context import FIRST_GROUP, ParseContext
from mtg_utils._card_ir.oracle.oracle_effect.sequence import sentence
from mtg_utils._card_ir.oracle.walk import links, next_group
from mtg_utils.testkit import test_phase_records

CHOICE = "for each player, choose target permanent that player controls"


def _as_many_as(players: str, least: int) -> dict:
    count = {"type": "PlayerCount", "filter": {"type": players}}
    return {"min": least, "max": {"type": "Ref", "qty": count}}


def _record(name: str) -> dict:
    (rec,) = test_phase_records(name)
    return rec


def _head(rec: dict) -> dict:
    return next(links((rec.get("abilities") or [None])[0] or _attack(rec)))


def _attack(rec: dict) -> dict:
    (trigger,) = [t for t in rec["triggers"] if t["mode"] == "Attacks"]
    return trigger["execute"]


@pytest.mark.parametrize(
    ("name", "kinds"),
    [
        (
            "Guff Rewrites History",
            ["Permanent", {"Non": "Enchantment"}, {"Non": "Land"}],
        ),
        ("Vaevictis Asmadi, the Dire", ["Permanent"]),
    ],
)
def test_one_target_of_each_player_is_chosen(name, kinds):
    before = _record(name)
    assert _head(before)["effect"]["type"] == "Unimplemented"
    chosen = _head(read_own_words(before))
    assert chosen["effect"]["type"] == "TargetOnly"
    assert chosen["effect"]["target"]["type_filters"] == kinds
    assert chosen["effect"]["target"]["controller"] == "TargetPlayer"
    assert chosen["multi_target"] == _as_many_as("All", 1)
    assert chosen["declares_chosen_group"] == 0


# invariant: the form is the one phase gives the choice where it reads it itself
def test_the_choice_is_written_as_phase_writes_it():
    """Kitesail Larcenist: "for each player, choose up to one other target artifact or
    creature that player controls"."""
    rec = _record("Kitesail Larcenist")
    (enters,) = [t for t in rec["triggers"] if t["mode"] == "ChangesZone"]
    typed = enters["execute"]
    words = (
        "For each player, choose up to one other target artifact or creature that "
        "player controls."
    )
    (clause,) = sentence(ParseContext(), words).clauses
    assert clause.body.effect == typed["effect"]
    assert clause.body.multi_target == typed["multi_target"] == _as_many_as("All", 0)
    assert clause.body.declares == typed["declares_chosen_group"] == 0


def test_an_object_chosen_is_numbered_by_its_place():
    """Phase numbers it by the instructions in front; a chosen player's number is
    counted over the card, from ``FIRST_GROUP`` on."""
    words = "Tap ~, then choose target creature."
    (_tap, choice) = sentence(ParseContext(), words).clauses
    assert choice.body.declares == 1
    chosen = {"declares_chosen_group": 0, "effect": {"type": "TargetOnly"}}
    assert next_group({"abilities": [chosen]}) == FIRST_GROUP
    chosen["declares_chosen_group"] = FIRST_GROUP + 1
    assert next_group({"abilities": [chosen]}) == FIRST_GROUP + 2


@pytest.mark.parametrize(
    "now",
    [
        # picked as it resolves, no target (Chaos Defiler)
        "for each player, choose a permanent that player controls",
        "for each player, choose two target permanents that player controls",
        "for each player, you may choose target permanent that player controls",
        # nobody's in particular: not one of each player's
        "for each player, choose target permanent",
        # a count of its own, of which phase has no record (Kaya, Spirits' Justice)
        "for each other player, choose target permanent that player controls",
    ],
)
# invariant: nothing read these sentences before the rule, and nothing may now
def test_a_near_sentence_is_left(now):
    text = json.dumps(_record("Vaevictis Asmadi, the Dire"), ensure_ascii=False)
    assert CHOICE in text
    near = json.loads(text.replace(CHOICE, now))
    assert read_own_words(near) == near


def test_any_number_of_opponents_may_be_none():
    """Windgrace's Judgment (CR 107.1c)."""
    said = "destroy target nonland permanent that player controls."
    ((some,), (each,)) = (
        sentence(ParseContext(), f"For {whom}, {said}").clauses
        for whom in ("any number of opponents", "each opponent")
    )
    assert some.body.effect == each.body.effect
    assert some.body.multi_target == _as_many_as("Opponent", 0)
    assert each.body.multi_target == _as_many_as("Opponent", 1)


# invariant: a sentence that differs in more than one field is not written over
@pytest.mark.parametrize(
    "name",
    ["Disorienting Choice", "Mega Flare", "Shellshock", "Windgrace's Judgment"],
)
def test_a_choice_phase_repeats_for_each_opponent_is_left(name):
    """Phase has it a choice of yours, one, repeated for each opponent: whose, how many
    and the repeat are three fields, and the door writes one."""
    rec = _record(name)
    assert read_own_words(rec) == rec
