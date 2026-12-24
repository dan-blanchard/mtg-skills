"""The turn a trigger's event is limited to (``_card_ir/oracle/oracle_trigger``)."""

import pytest

from mtg_utils._card_ir.oracle import oracle_trigger
from mtg_utils.testkit import test_phase_records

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
