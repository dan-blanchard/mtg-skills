"""Which object or player a word stands for (``_card_ir/oracle/context``): real cards on
which phase put another one in its place, and the near sentences that stay as they are."""

import json

import pytest

from mtg_utils._card_ir.oracle import read_own_words
from mtg_utils._card_ir.oracle.context import (
    SELF,
    ParseContext,
    whose,
)
from mtg_utils._card_ir.oracle.oracle_effect import sequence
from mtg_utils._card_ir.oracle.walk import links
from mtg_utils.testkit import test_phase_records

PARENT = {"type": "ParentTarget"}
ENCHANTED = {
    "type": "Typed",
    "type_filters": ["Creature"],
    "controller": None,
    "properties": [{"type": "EnchantedBy"}],
}


def _records(name: str) -> tuple[dict, dict]:
    (rec,) = test_phase_records(name)
    return rec, read_own_words(rec)


def _chain(rec: dict) -> list[dict]:
    """The bodies of the last trigger of a permanent, or of a card's last ability."""
    held = (rec.get("triggers") or rec["abilities"])[-1]
    return [*links(held.get("execute") or held)]


def _said(rec: dict, was: str, now: str) -> dict:
    """``rec`` with other words printed and phase's nodes left as they stand."""
    text = json.dumps(rec, ensure_ascii=False)
    assert was in text
    return json.loads(text.replace(was, now))


def _but(node: object, field: str) -> object:
    """``node`` with every ``field`` left out, to compare the rest."""
    if isinstance(node, dict):
        return {k: _but(v, field) for k, v in node.items() if k != field}
    return [_but(v, field) for v in node] if isinstance(node, list) else node


# ── The creature an Aura is on ───────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "state", "was"),
    [
        ("Howl of the Hunt", "Untap", PARENT),
        ("Ray of Frost", "Tap", SELF),
    ],
)
def test_the_enchanted_creature_of_two_cards_stays_as_phase_has_it(name, state, was):
    """ "If enchanted creature is red, tap it": phase has the wrong object, and two cards
    are no pattern for a line of ``assembly.WRITES_OVER`` over a back-reference (there
    were four before phase v0.155.0)."""
    before, after = _records(name)
    (held,) = _chain(before)
    assert held["effect"]["target"] == was
    assert held["effect"]["state"] == {"type": state}
    assert _chain(after)[0]["effect"]["target"] == was


def test_a_parked_condition_on_the_enchanted_permanent_is_the_triggers():
    """Volition Reins: "if enchanted permanent is tapped, untap it"."""
    before, after = _records("Volition Reins")
    assert _chain(before)[0]["effect"]["type"] == "Unimplemented"
    on = {**ENCHANTED, "type_filters": ["Permanent"]}
    assert _chain(after)[0]["effect"]["target"] == on
    asked = [{"type": "EnchantedBy"}, {"type": "Tapped"}]
    assert after["triggers"][-1]["condition"] == {
        "type": "ControlsType",
        "filter": {**on, "properties": asked},
    }


@pytest.mark.parametrize(
    "now",
    [
        "unless enchanted creature is a Wolf or Werewolf, untap that creature",
        "if enchanted creature isn't a Wolf or Werewolf, untap that creature",
        "if enchanted creature is a Wolf and Werewolf, untap that creature",
        "if enchanted creature is a Wolf or Werewolf, untap that land",
        "if enchanted creature is a Wolf or Werewolf, untap that creature this turn",
    ],
)
def test_a_near_sentence_of_the_enchanted_creature_is_left(now):
    before, _after = _records("Howl of the Hunt")
    was = "if enchanted creature is a Wolf or Werewolf, untap that creature"
    near = _said(before, was, now)
    assert read_own_words(near) == near


def test_two_fields_that_differ_are_left():
    """Narcolepsy: phase asks whether the Aura is untapped and taps the Aura."""
    before, after = _records("Narcolepsy")
    assert _chain(before)[0]["effect"]["target"] == SELF
    assert after == before


# ── That player's permanents ─────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "much"), [("Chandra's Flame Wave", 2), ("Chandra, Flame's Fury", 10)]
)
def test_damage_to_a_player_and_to_each_creature_of_theirs(name, much):
    before, after = _records(name)
    held = next(a for a in before["abilities"] if "each creature" in json.dumps(a))
    at = before["abilities"].index(held)
    assert held["effect"]["type"] == "Unimplemented"
    player, creatures = [*links(after["abilities"][at])][:2]
    amount = {"type": "Fixed", "value": much}
    assert player["effect"] == {
        "type": "DealDamage",
        "amount": amount,
        "target": {"type": "Player"},
    }
    number = player["declares_chosen_group"]
    assert creatures["effect"]["type"] == "DamageAll"
    assert creatures["effect"]["amount"] == amount
    assert creatures["effect"]["target"]["controller"] == {
        "DeclaredPlayer": {"group": number}
    }


# invariant: phase types this one itself, with an amount for each half
def test_two_amounts_are_read_as_phase_has_them():
    (rec,) = test_phase_records("Radiating Lightning")
    parked = json.loads(json.dumps(rec))
    (head,) = parked["abilities"]
    head["sub_ability"], head["declares_chosen_group"] = None, None
    words = str(head["description"]).removesuffix(".")
    head["effect"] = {"type": "Unimplemented", "name": "x", "description": words}
    (first, second) = _chain(read_own_words(parked))
    (whom, theirs) = _chain(rec)
    assert first["effect"] == whom["effect"]
    assert _but(second["effect"], "controller") == _but(theirs["effect"], "controller")
    number = first["declares_chosen_group"]
    whose_they_are = {"DeclaredPlayer": {"group": number}}
    assert second["effect"]["target"]["controller"] == whose_they_are


def test_that_player_is_the_one_chosen_and_nobody_where_two_are_named():
    chosen = {"type": "DeclaredPlayer", "group": 7}
    ctx = ParseContext().with_a_player_chosen(chosen)
    assert ctx.player == chosen
    assert whose(chosen) == {"DeclaredPlayer": {"group": 7}}
    assert whose({"type": "TriggeringPlayer"}) == "TriggeringPlayer"
    assert ctx.with_a_player_chosen({"type": "TargetPlayer"}).player is None
    beside_the_events = ParseContext(player={"type": "TriggeringPlayer"})
    assert beside_the_events.with_a_player_chosen(chosen).player is None


# ── The card itself, and what it did something to ────────────────────────────


@pytest.mark.parametrize("name", ["Kjeldoran Elite Guard", "Heart Wolf", "Runesword"])
def test_the_card_is_sacrificed_when_the_creature_leaves(name):
    before, after = _records(name)
    old, new = (
        json.loads(json.dumps(_chain(rec)[1]["effect"])) for rec in (before, after)
    )
    assert old["condition"]["filter"] == new["condition"]["filter"] == PARENT
    assert old["effect"]["effect"]["target"] == PARENT
    assert new["effect"]["effect"]["target"] == SELF


def test_the_card_is_destroyed_when_the_creature_dies():
    before, after = _records("Sandals of Abdallah")
    old, new = (_chain(rec)[1]["effect"]["effect"]["effect"] for rec in (before, after))
    assert (old["type"], old["target"]) == ("Destroy", PARENT)
    assert new == {**old, "target": SELF}


@pytest.mark.parametrize(
    "now",
    [
        "When that creature leaves the battlefield, sacrifice ~",
        "When that creature leaves the battlefield this turn, sacrifice it",
        "When that creature leaves the battlefield this turn, you may sacrifice ~",
        "When that land leaves the battlefield this turn, sacrifice ~",
    ],
)
def test_a_near_sentence_of_the_one_that_leaves_is_left(now):
    before, _after = _records("Kjeldoran Elite Guard")
    was = "When that creature leaves the battlefield this turn, sacrifice ~"
    near = _said(before, was, now)
    assert read_own_words(near) == near


# ── A target of its own ──────────────────────────────────────────────────────


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.parametrize("name", ["Snaremaster Sprite", "Stunning Shot"])
def test_a_new_target_is_not_the_one_before(name):
    """Phase had the new one as the one before through v0.148.0."""
    rec, same = _records(name)
    new = _chain(rec)[1]
    assert same == rec
    assert new["effect"]["target"] == {
        "type": "Typed",
        "type_filters": ["Creature"],
        "controller": "Opponent",
        "properties": [],
    }
    assert _chain(rec)[2]["effect"]["target"] == PARENT  # "it" is that new target


@pytest.mark.parametrize(
    "now",
    [
        "When you do, tap target creature an opponent controls and two others",
        "When you don't, tap target creature an opponent controls",
        "When you do, tap that creature",
    ],
)
def test_a_near_sentence_of_a_new_target_is_left(now):
    before, _after = _records("Snaremaster Sprite")
    was = "When you do, tap target creature an opponent controls"
    near = _said(before, was, now)
    assert read_own_words(near) == near


@pytest.mark.parametrize(
    "now",
    [
        "~ deals 10 damage to target player or each creature that player controls",
        "~ deals 10 damage to target player and each creature you don't control twice",
        "~ deals 10 damage to each opponent and each creature that player controls",
    ],
)
def test_a_near_sentence_of_a_player_and_their_creatures_is_left(now):
    before, _after = _records("Chandra, Flame's Fury")
    was = "~ deals 10 damage to target player and each creature that player controls"
    near = _said(before, was, now)
    assert read_own_words(near) == near


def test_when_you_do_is_a_trigger_of_its_own():
    """Rankle, Pitiless Trickster: "When you do, each player discards a card and
    sacrifices a creature of their choice" (CR 603.12)."""
    before, after = _records("Rankle, Pitiless Trickster")
    (was, now) = ([*links(r["triggers"][0]["execute"])] for r in (before, after))
    assert was[1]["effect"]["type"] == "Unimplemented"
    _pays, discards, sacrifices = now
    assert discards["condition"] == {"type": "WhenYouDo"}
    assert discards["player_scope"] == sacrifices["player_scope"] == {"type": "All"}
    assert discards["effect"]["type"] == "Discard"
    assert sacrifices["effect"]["target"]["type_filters"] == ["Creature"]


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    "names",
    [
        ("Kjeldoran Elite Guard", "Heart Wolf", "Runesword", "Sandals of Abdallah"),
    ],
)
def test_which_object_canary(names):
    """Fails once phase names the right one on one of them itself: take the rule's line
    out of ``assembly.WRITES_OVER`` where no other card needs it."""
    for name in names:
        before, after = _records(name)
        assert _but(before, "target") == _but(after, "target")
        assert before != after, name


# ── Two objects in one instruction ───────────────────────────────────────────


@pytest.mark.parametrize(
    ("deals", "read"),
    [
        ("~ deals 2 damage to target creature.", False),
        # the creature that deals it, or this card, which it hits?
        ("It deals 2 damage to ~.", False),
        ("You gain 2 life.", True),
    ],
)
def test_it_is_not_told_behind_damage_between_two(deals, read):
    first = "Target creature gets +1/+1 until end of turn."
    ctx = ParseContext()
    for one in (first, deals):
        said = sequence.sentence(ctx, one)
        assert said is not None
        ctx = said.after
    assert (sequence.sentence(ctx, "Untap it.") is not None) == read


def test_what_is_done_when_you_do_is_said_of_each_instruction():
    """ "When you do, each player discards a card and sacrifices a creature": one
    reflexive ability (CR 603.12), and phase says so on each body of seven cards."""
    _before, after = _records("Rankle, Pitiless Trickster")
    (enters,) = [t for t in after["triggers"] if t["mode"] == "ChangesZone"]
    _pays, *does = links(enters["execute"])
    assert [body["condition"] for body in does] == [{"type": "WhenYouDo"}] * 2
