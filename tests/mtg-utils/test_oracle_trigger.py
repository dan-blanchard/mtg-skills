"""The turn a trigger's event is limited to, and the "if" right behind it
(``_card_ir/oracle/oracle_trigger``)."""

import copy

import pytest

from mtg_utils._card_ir.crosswalk import tag_of
from mtg_utils._card_ir.mirror.runtime import MISSING
from mtg_utils._card_ir.oracle import oracle_trigger, read_own_words
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card, test_phase_records

MINE, THEIRS = "OnlyDuringYourTurn", "OnlyDuringOpponentsTurn"


def _limits(name: str) -> tuple[dict, dict]:
    rec = test_phase_records(name)[0]
    before = [(t["constraint"], t["condition"]) for t in rec["triggers"]]
    assert oracle_trigger.type_whose_turn(rec), name
    after = [(t["constraint"], t["condition"]) for t in rec["triggers"]]
    return next((a, b) for a, b in zip(before, after, strict=True) if a != b)


@pytest.mark.parametrize(
    ("name", "limit"),
    [
        ("Vampire Scrivener", MINE),
        ("Brotherhood Scribe", MINE),
        ("The Watcher in the Water", THEIRS),
    ],
)
def test_the_turn_is_the_triggers_constraint(name, limit):
    _before, (constraint, _condition) = _limits(name)
    assert constraint == {"type": limit}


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
    before, (constraint, condition) = _limits(name)
    assert constraint == before[0]
    assert condition == {"type": "DuringPlayersTurn", "player": {"type": player}}


def _said(words: str) -> dict:
    held = {"constraint": None, "condition": None, "execute": {}}
    return {"triggers": [{"mode": "Drawn", "description": words, **held}]}


@pytest.mark.parametrize(
    "words",
    [
        "When ~ enters, you may cast creature spells during your turn, and draw.",
        'When ~ enters, create a token with "Whenever you gain life during your turn, X"',
        "When ~ dies, whenever a creature attacks during an opponent's turn, draw.",
        "Whenever a creature dies, except during your turn, draw a card.",
        "Whenever a creature dies except during your turn, draw a card.",
        "Whenever you draw a card during your turn other than the first, draw a card.",
        "Whenever you draw a card during your next turn, draw a card.",
        "Whenever a creature that entered during your turn, or a token, dies, draw.",
        "Whenever you sacrifice a token that entered during your turn, draw a card.",
        "Whenever a creature deals damage to you during their turn, draw a card.",
        "Whenever ~ attacks, if a creature died during your turn, draw a card.",
        "Whenever a creature dies during combat on your turn, draw a card.",
        "Whenever a creature dies other than during your turn, draw a card.",
        "Whenever a creature dies unless during your turn, draw a card.",
        "Whenever a creature dies not during your turn, draw a card.",
        "Whenever you draw a card outside of your draw step during your turn, draw.",
        "Whenever a spell cast during your turn, resolves, draw a card.",
        "Whenever ~ enters or a creature dies during your turn, draw a card.",
        "Whenever you gain life or draw a card during your turn, draw a card.",
        "Whenever another player or a creature attacks during their turn, draw a card.",
        "At the beginning of each upkeep during your turn, draw a card.",
        "Whenever a creature attacks during their turn, draw a card.",
        "Whenever ~ attacks during your turn, or whenever ~ blocks, draw a card.",
    ],
)
def test_a_turn_said_elsewhere_or_otherwise_is_refused(words):
    assert not oracle_trigger.type_whose_turn(_said(words))


# invariant: each is one event, read whole; a word more in it is refused above
@pytest.mark.parametrize(
    "event",
    [
        "Whenever a creature dies",
        "Whenever you draw a card",
        "Whenever ~ enters",
        "Whenever ~ or another creature you control dies",
        "Whenever enchanted creature becomes tapped",
        "Whenever another player gains life",
        "Whenever you cast a blue or black creature spell",
    ],
)
def test_a_turn_behind_a_whole_event_is_read(event):
    rec = _said(f"{event} during your turn, draw a card.")
    assert oracle_trigger.type_whose_turn(rec)
    assert rec["triggers"][0]["constraint"] == {"type": MINE}


def test_a_list_of_kinds_does_not_end_the_event():
    rec = _said(
        "Whenever an artifact, creature, or land enters during your turn, draw a card."
    )
    assert oracle_trigger.type_whose_turn(rec)
    assert rec["triggers"][0]["constraint"] == {"type": MINE}


@pytest.mark.retirement_canary
@pytest.mark.parametrize("name", ["Vampire Scrivener", "The Watcher in the Water"])
def test_dropped_turn_canary(name):
    """Fails once phase keeps the turn of such an event itself."""
    before, _after = _limits(name)
    assert before[0] is None


def test_a_turn_beside_another_condition_keeps_both():
    """Captain America's sentence, with a limit of once a turn standing where phase
    wrote the turn's: the turn is laid beside its "if", not over it."""
    words = (
        "Whenever a creature you control becomes tapped during your turn, if it's the "
        "first time that creature has become tapped this turn, untap it."
    )
    first = {"type": "FirstTimeObjectTappedThisTurn"}
    trig = {
        "mode": "BecomesTapped",
        "description": words,
        "constraint": {"type": "OncePerTurn"},
        "condition": first,
        "execute": {},
    }
    assert oracle_trigger.type_whose_turn({"triggers": [trig]})
    turn = {"type": "DuringPlayersTurn", "player": {"type": "Controller"}}
    assert trig["condition"] == {"type": "And", "conditions": [first, turn]}
    assert trig["constraint"] == {"type": "OncePerTurn"}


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
        ("Bloodstone Goblin", {"type": "AdditionalCostPaid"}),
        ("Hallar, the Firefletcher", {"type": "AdditionalCostPaid"}),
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


def test_a_condition_on_the_trigger_or_a_parked_instruction_is_left_alone():
    words = "Whenever ~ attacks, if your team played two or more lands, draw a card."
    asks = _asks(words, condition=YOUR_TURN)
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
    rec = _asks(words, mode="Drawn", constraint={"type": "OncePerTurn"})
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
