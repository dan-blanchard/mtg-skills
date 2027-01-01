"""The turn a trigger's event is limited to (phase's own), and the "if" behind it
(``_card_ir/oracle/oracle_trigger``)."""

import copy

import pytest

from mtg_utils._card_ir.crosswalk import tag_of
from mtg_utils._card_ir.mirror.runtime import MISSING
from mtg_utils._card_ir.oracle import oracle_trigger, read_own_words
from mtg_utils._card_ir.trees import corrected_record, trees_for
from mtg_utils.testkit import test_card, test_phase_records

MINE, THEIRS = "OnlyDuringYourTurn", "OnlyDuringOpponentsTurn"


def _limits(name: str) -> list[tuple]:
    rec = corrected_record(test_phase_records(name)[0])
    return [(t["constraint"], t["condition"]) for t in rec["triggers"]]


# invariant: our own rule laid the turn on the event until phase kept it (v0.155.0)
@pytest.mark.parametrize(
    ("name", "limit"),
    [
        ("Vampire Scrivener", MINE),
        ("Brotherhood Scribe", MINE),
        ("The Watcher in the Water", THEIRS),
    ],
)
def test_the_turn_is_the_triggers_constraint(name, limit):
    assert ({"type": limit}, None) in _limits(name)


# invariant: as above
@pytest.mark.parametrize(
    ("name", "player"),
    [
        ("Interface Ace", "Controller"),
        ("Tolls of War", "Controller"),
        ("Thoughtsteal Sprites", "Opponent"),
        ("Sandswirl Wanderglyph", "TriggeringPlayer"),
    ],
)
def test_beside_another_limit_it_is_a_condition(name, player):
    turn = {"type": "DuringPlayersTurn", "player": {"type": player}}
    assert turn in [held for _limit, held in _limits(name)]


# ── The "if" right behind the event ──────────────────────────────────────────

MAIN_PHASE = {"type": "CurrentPhaseIs", "phases": ["PreCombatMain", "PostCombatMain"]}
YOUR_TURN = {"type": "DuringPlayersTurn", "player": {"type": "Controller"}}
SUSPECTED = {
    "type": "Typed",
    "type_filters": [],
    "controller": None,
    "properties": [{"type": "Suspected"}],
}


def _guarded(name: str) -> tuple[dict, dict]:
    """The one trigger of ``name`` whose "if" phase wrote on the instruction alone, and
    the same as our parser leaves it."""
    (rec,) = test_phase_records(name)
    both = zip(rec["triggers"], read_own_words(rec)["triggers"], strict=True)
    ((before, after),) = [(a, b) for a, b in both if a != b]
    return before, after


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.parametrize(
    ("name", "asked"),
    [
        # "if the gift was promised": the card's next trigger holds the same words'
        # condition where it belongs
        ("Scrapshooter", {"type": "AdditionalCostPaid", "origin": "Gift"}),
        ("Starforged Sword", {"type": "AdditionalCostPaid", "origin": "Gift"}),
        # "if evidence was collected", "if its additional cost was paid", "if that spell
        # was kicked"
        ("Vitu-Ghazi Inspector", {"type": "AdditionalCostPaid"}),
        ("Spotlight Falcon", {"type": "AdditionalCostPaid"}),
        ("Graven Archfiend", {"type": "AdditionalCostPaid"}),
        # "if ~ wasn't kicked"
        ("Skizzik", {"type": "Not", "condition": {"type": "AdditionalCostPaid"}}),
        # "if it's your main phase"
        ("All-Out Assault", {"type": "And", "conditions": [MAIN_PHASE, YOUR_TURN]}),
        (
            "Moraug, Fury of Akoum",
            {"type": "And", "conditions": [MAIN_PHASE, YOUR_TURN]},
        ),
        # "if ~ is suspected"
        ("Frantic Scapegoat", {"type": "SourceMatchesFilter", "filter": SUSPECTED}),
    ],
)
def test_the_if_behind_the_event_is_the_triggers_own(name, asked):
    before, after = _guarded(name)
    assert after["condition"] == asked
    # and nothing else of the trigger moves
    does = {**before["execute"], "condition": None}
    assert after == {**before, "condition": asked, "execute": does}


@pytest.mark.parametrize(
    ("name", "counted", "least"),
    [
        ("Sanguine Spy", "ObjectCountDistinct", 5),
        ("Planar Collapse", "ObjectCount", 4),
        ("Impending Disaster", "ObjectCount", 7),
        ("March of the Canonized", "Devotion", 7),
        # our own grammar reads this clause too, and as phase does
        ("Kyoshi Warrior Exemplars", "ObjectCount", 8),
    ],
)
def test_a_number_asked_behind_the_event_keeps_its_fields(name, counted, least):
    before, after = _guarded(name)
    asked, held = after["condition"], before["execute"]["condition"]
    assert (held["type"], asked["type"]) == ("QuantityCheck", "QuantityComparison")
    assert asked["lhs"]["qty"]["type"] == counted
    assert (asked["comparator"], asked["rhs"]["value"]) == ("GE", least)
    assert {**held, "type": None} == {**asked, "type": None}


def test_a_number_against_a_number_keeps_both():
    """ED-E: "if the number of attacking creatures is greater than the number of quest
    counters on ~"."""
    before, after = _guarded("ED-E, Lonesome Eyebot")
    asked, held = after["condition"], before["execute"]["condition"]
    assert (asked["type"], asked["comparator"]) == ("QuantityComparison", "GT")
    assert asked["rhs"]["qty"]["type"] == "CountersOn"
    assert (asked["lhs"], asked["rhs"]) == (held["lhs"], held["rhs"])


def test_other_is_other_than_the_events_object():
    """Portcullis: "whenever a creature enters, if there are two or more other creatures
    on the battlefield": than the one that enters. On the instruction phase has other
    than the card, an artifact; on a trigger of the same words the event's object."""
    before, after = _guarded("Portcullis")
    asked, held = after["condition"], before["execute"]["condition"]
    others = [q["lhs"]["qty"]["filter"]["properties"][0] for q in (held, asked)]
    assert others == [{"type": "Another"}, {"type": "OtherThanTriggerObject"}]
    (rec,) = test_phase_records("Lifeline")
    (theirs,) = [t["condition"] for t in rec["triggers"]]
    assert others[1] in theirs["lhs"]["qty"]["filter"]["properties"]


def test_a_clause_phase_read_by_half_is_read_whole():
    """Avengers Assemble!: "if you attacked with a Hero this turn or a Hero entered the
    battlefield under your control this turn", of which phase holds the attack alone."""
    before, after = _guarded("Avengers Assemble!")
    assert before["execute"]["condition"]["lhs"]["qty"]["type"] == "AttackedThisTurn"
    asked = after["condition"]
    assert asked["type"] == "Or"
    counts = [one["lhs"]["qty"] for one in asked["conditions"]]
    kinds = ["AttackedThisTurn", "BattlefieldEntriesThisTurn"]
    assert [qty["type"] for qty in counts] == kinds
    assert all(q["filter"]["type_filters"] == [{"Subtype": "Hero"}] for q in counts)


@pytest.mark.parametrize(
    "name",
    [
        # phase's trigger has no form with the same fields: what two objects share, what
        # is asked of a target
        "Cemetery Protector",
        "Momentum Rumbler",
        # "its mana value", of the object the instruction is done to (phase: Recipient):
        # no such object is there as the spell is cast
        "Obscura Ascendancy",
        # three conditions in a list, the instruction parked, one of them typed
        "Happily Ever After",
    ],
)
def test_an_if_the_triggers_slot_cannot_say_stays_on_the_instruction(name):
    (rec,) = test_phase_records(name)
    held = copy.deepcopy(rec)
    assert not oracle_trigger.type_the_if_behind_the_event(rec)
    assert rec == held


LANDS = {
    "type": "QuantityCheck",
    "lhs": {"type": "Ref", "qty": {"type": "LandsPlayedThisTurn"}},
    "comparator": "GE",
    "rhs": {"type": "Fixed", "value": 2},
}


def _asks(words: str, held: dict = LANDS, **about) -> dict:
    does = {"effect": {"type": "Draw"}, "condition": held}
    trig = {"mode": "Attacks", "description": words, "constraint": None}
    return {"triggers": [{**trig, "condition": None, "execute": does, **about}]}


# invariant: how the refused sentences below read where the one word is right
@pytest.mark.parametrize(
    "words",
    [
        "Whenever ~ attacks, if your team played two or more lands, draw a card.",
        "Whenever an artifact, creature, or land enters, if it was fun, draw a card.",
        "Whenever ~ attacks, if it was fun, draw a card. If you do, discard a card.",
        "Whenever ~ attacks, if it was white and black, draw a card.",
        "Whenever ~ attacks, if its power is seven or greater, draw a card.",
    ],
)
def test_an_if_of_one_condition_goes_to_the_trigger(words):
    rec = _asks(words)
    assert oracle_trigger.type_the_if_behind_the_event(rec)
    (trig,) = rec["triggers"]
    assert trig["condition"] == {**LANDS, "type": "QuantityComparison"}
    assert trig["execute"]["condition"] is None


@pytest.mark.parametrize(
    "words",
    [
        # behind the instruction, and in a sentence of its own (CR 603.4)
        "Whenever ~ attacks, draw a card if your team played two or more lands.",
        "Whenever ~ attacks, draw a card, if your team played two or more lands.",
        "Whenever ~ attacks, draw a card. If your team played two or more lands, draw.",
        "Whenever ~ attacks, then if your team played two or more lands, draw a card.",
        "Whenever ~ attacks, unless your team played two or more lands, draw a card.",
        # in the event
        "Whenever ~ attacks if your team played two or more lands, draw a card.",
        # two conditions, and phase holds one
        "Whenever ~ attacks, if it was fun or your team won, draw a card.",
        "Whenever ~ attacks, if it was fun and your team won, draw a card.",
        # no instruction behind it
        "Whenever ~ attacks, if your team played two or more lands",
    ],
)
def test_an_if_said_elsewhere_or_of_two_is_refused(words):
    assert not oracle_trigger.type_the_if_behind_the_event(_asks(words))


def test_an_if_that_phase_reads_otherwise_than_our_grammar_is_refused():
    """One of the two readings is wrong, and nothing says which."""
    words = "Whenever ~ attacks, if you played three or more lands this turn, draw."
    assert not oracle_trigger.type_the_if_behind_the_event(_asks(words))
    ours = {**LANDS["lhs"]["qty"], "player": {"type": "Controller"}}
    same = {**LANDS, "lhs": {"type": "Ref", "qty": ours}}
    assert not oracle_trigger.type_the_if_behind_the_event(_asks(words, same))
    three = {**same, "rhs": {"type": "Fixed", "value": 3}}
    assert oracle_trigger.type_the_if_behind_the_event(_asks(words, three))


# invariant: asked as phase v0.155.0 says it, and the base has that pin
def test_a_condition_on_the_trigger_or_a_parked_instruction_is_left_alone():
    words = "Whenever ~ attacks, if your team played two or more lands, draw a card."
    asks = _asks(words, condition=LANDS)
    assert not oracle_trigger.type_the_if_behind_the_event(asks)
    parked = {"type": "Unimplemented", "name": "x", "description": "draw a card"}
    does = {"effect": parked, "condition": LANDS}
    asks = _asks(words, execute=does)
    assert not oracle_trigger.type_the_if_behind_the_event(asks)


def test_the_turn_of_the_event_is_laid_beside_the_if():
    words = (
        "Whenever you draw a card during your turn, if your team played two or more "
        "lands, draw a card."
    )
    once = {"type": "OncePerTurn"}
    rec = _asks(words, mode="Drawn", constraint=once, condition=YOUR_TURN)
    (trig,) = read_own_words(rec)["triggers"]
    asked = {**LANDS, "type": "QuantityComparison"}
    assert trig["condition"] == {"type": "And", "conditions": [asked, YOUR_TURN]}
    assert trig["constraint"] == {"type": "OncePerTurn"}


def test_the_tree_of_a_card_holds_it_on_the_trigger():
    """The public entry, as every reader downstream asks it."""
    (tree,) = trees_for(test_card("All-Out Assault"))
    (unit,) = [u for u in tree.units if u.origin == "trigger"]
    assert tag_of(unit.node.condition) == "And"
    assert unit.node.execute.condition in (None, MISSING)


# invariant: phase's own record, not our tree
@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    "name", ["Avengers Assemble!", "All-Out Assault", "Sanguine Spy", "Scrapshooter"]
)
def test_phase_writes_the_if_behind_the_event_on_the_instruction_canary(name):
    """Fails once phase types it on the trigger itself: look at the rule again."""
    (rec,) = test_phase_records(name)
    on = [(t["condition"], t["execute"]["condition"]) for t in rec["triggers"]]
    assert any(own is None and held is not None for own, held in on)
