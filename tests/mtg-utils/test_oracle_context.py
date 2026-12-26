"""What "it", "that creature", "that player" and "other" stand for (``_card_ir/oracle/
context``): given where the words name one, and no sentence is read past the rest."""

import copy
import itertools

import pytest

from mtg_utils._card_ir.oracle import read_own_words
from mtg_utils._card_ir.oracle.context import (
    EVENTS,
    SELF,
    TRIGGERING,
    UNTOLD,
    ParseContext,
    acted_on,
    of_trigger,
)
from mtg_utils._card_ir.oracle.oracle_effect.sequence import sentence
from mtg_utils._card_ir.oracle.oracle_trigger import named_by
from mtg_utils._card_ir.oracle.walk import links
from mtg_utils._card_ir.trees import _committed_schema, drifted_faces
from mtg_utils.testkit import test_phase_records

YOURS = {
    "type": "Typed",
    "type_filters": ["Creature"],
    "controller": "You",
    "properties": [{"type": "Another"}],
}
THEIRS = {**YOURS, "controller": "Opponent", "properties": []}
ENTERS = ("When ~ enters", {"mode": "ChangesZone", "valid_card": SELF})
ANOTHER_ENTERS = (
    "Whenever another creature you control enters",
    {"mode": "ChangesZone", "valid_card": YOURS},
)


def _parked(words: str) -> dict:
    effect = {"type": "Unimplemented", "name": "x", "description": words}
    rest = dict.fromkeys(("cost", "sub_ability", "duration", "condition"))
    return {"kind": "Spell", "effect": effect, "optional": False, **rest}


def _behind(event: tuple[str, dict], words: str) -> dict:
    """A record with ``words`` parked behind ``event``."""
    said, fields = event
    trig = {"execute": _parked(words), "description": f"{said}, {words}", **fields}
    rest = {"constraint": None, "condition": None, "optional": False}
    return {"triggers": [{**rest, **trig}]}


def _opens(words: str) -> str:
    """``words`` as a sentence begins with them."""
    return words[0].upper() + words[1:]


def _spell(words: str) -> dict:
    return {"abilities": [{**_parked(words), "description": words}]}


def _target(rec: dict, *, last: bool = True) -> dict | None:
    """What the last instruction read acts on; ``None`` where nothing was read."""
    out = read_own_words(rec)
    if out is rec:
        return None
    body = out["triggers"][0]["execute"] if "triggers" in out else out["abilities"][0]
    while last and body["sub_ability"]:
        body = body["sub_ability"]
    return body["effect"]["target"]


# ── What an event names, on real cards ───────────────────────────────────────


def _event(name: str, starts: str) -> ParseContext:
    for rec in test_phase_records(name):
        for trig in rec["triggers"]:
            if str(trig["description"]).startswith(starts):
                return named_by(trig)
    raise AssertionError(f"{name} prints no {starts!r}")


@pytest.mark.parametrize(
    ("name", "starts"),
    [
        ("Kaijin of the Vanishing Touch", "Whenever ~ blocks a creature"),
        ("Creepy Doll", "Whenever ~ deals combat damage to a creature"),
        ("Tephraderm", "Whenever a creature deals damage to ~"),
        ("Akroan Crusader", "Whenever you cast a spell that targets ~"),
        ("Blood Reckoning", "Whenever a creature attacks you or a planeswalker"),
        ("Autarch Mammoth", "Whenever ~ attacks while saddled"),
    ],
)
# invariant: these six were left before; the seventh, read now, stands in the next test
def test_an_event_of_two_objects_names_none(name, starts):
    told = _event(name, starts)
    assert told.event == UNTOLD
    assert told.it() is None
    assert told.that("creature") is None
    assert told.player is None


@pytest.mark.parametrize(
    ("name", "starts", "it", "player"),
    [
        ("Shatterskull Charger", "At the beginning of your end", None, None),
        ("Alexios, Deimos of Kosmos", "At the beginning of", None, "ScopedPlayer"),
        ("Aang, A Lot to Learn", "Whenever another creature", TRIGGERING, None),
        ("Exalted Angel", "Whenever ~ deals damage", SELF, None),
        ("Bushi Tenderfoot", "When a creature dealt damage by ~", TRIGGERING, None),
        ("Impaler Shrike", "Whenever ~ deals", SELF, "TriggeringPlayer"),
        ("Jet, Freedom Fighter", "When ~ dies", SELF, None),
        ("Korvold, Fae-Cursed King", "Whenever you sacrifice", TRIGGERING, None),
        ("Vampire Scrivener", "Whenever you gain life", None, None),
    ],
)
def test_an_event_of_one_object_names_it(name, starts, it, player):
    told = _event(name, starts)
    assert told.event != UNTOLD
    assert (told.event and told.event.node) == it
    assert told.player == (player and {"type": player})


# invariant: the closed table is asked, and nothing beside it
def test_an_event_outside_the_table_names_nothing():
    trig = {"mode": "Attacks", "valid_card": SELF, "description": "Whenever ~ attacks,"}
    assert "Exploited" not in EVENTS
    assert named_by(trig).event is not None
    assert named_by({**trig, "mode": "Exploited"}).event == UNTOLD
    assert named_by({**trig, "mode": {"Unknown": "x"}}).event == UNTOLD
    assert named_by({**trig, "batched": True}).event == UNTOLD


HITS = ("Whenever ~ deals combat damage to", {"mode": "DamageDone"})


def _hits(whom: str, target: dict | None) -> tuple[str, dict]:
    said, mode = HITS
    fields = {"valid_card": None, "valid_source": SELF, "valid_target": target}
    return f"{said} {whom}", {**mode, **fields}


@pytest.mark.parametrize("words", ["tap it.", "that player loses 1 life."])
def test_the_one_who_was_hit_is_a_player(words):
    """ "An opponent" has no kind of object; "a creature an opponent controls" has."""
    opponent = {**THEIRS, "type_filters": []}
    assert _target(_behind(_hits("an opponent", opponent), words))
    hit = _hits("a creature an opponent controls", THEIRS)
    assert _target(_behind(hit, words)) is None
    assert of_trigger(hit[1]).event == UNTOLD
    assert of_trigger(hit[1]).player is None


def test_no_player_was_named_by_damage_alone():
    """Phase's field for the player hit holds a "target player" of the body too."""
    fields = _hits("a player", {"type": "Player"})[1]
    words = "that player loses 1 life."
    assert _target(_behind(("Whenever ~ deals damage to a player", fields), words))
    assert _target(_behind(("Whenever ~ deals damage", fields), words)) is None


# ── What the instruction before named ────────────────────────────────────────


@pytest.mark.parametrize(
    "first",
    [
        "mill a card",
        "discard a card",
        "sacrifice a creature",
        "each opponent sacrifices a creature of their choice",
        "tap all creatures you control",
        "tap up to two target creatures",
        "~ deals 2 damage to target creature",
        "~ deals 2 damage to any target",
        "~ deals 2 damage to you",
        "create two 1/1 white Soldier creature tokens",
    ],
)
def test_an_instruction_that_names_another_object_ends_it(first):
    """Behind it "it" is not the event's object any more, and no rule says which."""
    alone = _behind(ENTERS, f"{first}.")
    assert read_own_words(alone) is not alone
    assert _target(_behind(ENTERS, f"{first}. Untap it.")) is None
    assert _target(_behind(ENTERS, "you gain 2 life. Untap it.")) == SELF


def test_a_body_done_by_several_names_no_one_target():
    """Arena: "Tap target creature you control and target creature of an opponent's
    choice they control"."""
    abilities = test_phase_records("Arena")[0]["abilities"]
    body = next(b for a in abilities for b in links(a) if b.get("instruction_join"))
    assert acted_on(body) == UNTOLD
    one = acted_on({**body, "instruction_join": None})
    assert one is not None
    assert one.kinds == {"creature", "permanent"}


def test_that_kind_is_asked_of_what_was_named():
    counter = "Put a +1/+1 counter on that creature."
    assert _target(_spell(f"Destroy target creature. {counter}"))
    assert _target(_spell(f"Destroy target land. {counter}")) is None
    assert _target(_spell(f"Destroy target artifact or creature. {counter}")) is None


# ── What the condition spoke of ──────────────────────────────────────────────


@pytest.mark.parametrize("event", [ENTERS, ANOTHER_ENTERS], ids=["~", "another"])
@pytest.mark.parametrize(
    ("condition", "told"),
    [
        ("you control a creature with power 4 or greater", False),
        ("you control an artifact", False),
        ("you've cast a creature spell this turn", False),
        ("you control three or more artifacts", True),
        ("you haven't cast a spell from your hand this turn", True),
        ("it's your turn", True),
    ],
)
def test_a_condition_that_asks_for_an_object_may_be_meant(event, condition, told):
    rec = _behind(event, f"if {condition}, put a stun counter on it.")
    expected = SELF if event is ENTERS else TRIGGERING
    assert _target(rec) == (expected if told else None)


# invariant: it stood already, and no test told when it was taken out
def test_the_event_names_one_object_and_the_condition_another():
    words = "if ~ has a ki counter on it, put a stun counter on"
    assert _target(_behind(ENTERS, f"{words} it.")) == SELF
    assert _target(_behind(ANOTHER_ENTERS, f"{words} it.")) is None
    assert _target(_behind(ANOTHER_ENTERS, f"{words} that creature.")) == TRIGGERING


def test_that_creature_may_be_the_one_the_condition_asked_for():
    words = "put a stun counter on that creature."
    assert _target(_behind(ANOTHER_ENTERS, f"if it's your turn, {words}")) == TRIGGERING
    asked = f"if you control a creature with power 4 or greater, {words}"
    assert _target(_behind(ANOTHER_ENTERS, asked)) is None


def test_a_condition_of_two_objects_names_neither():
    counter, put = "~ has a ki counter on it", "put a stun counter on it."
    both = f"if {counter} and ~ is tapped, {put}"
    assert _target(_behind(ENTERS, both)) == SELF
    other = f"if {counter} and you control an artifact, {put}"
    assert _target(_behind(ENTERS, other)) is None


def test_an_event_said_otherwise_than_phase_holds_it_names_nothing():
    """The words and phase's fields are two witnesses; where they differ, neither is
    believed, and a condition in front of the instruction does not settle it."""
    body = "if ~ has a ki counter on it, put a stun counter on it."
    gain = {"mode": "LifeGained"}
    assert _target(_behind(("Whenever you gain life", gain), body)) == SELF
    assert _target(_behind(("Whenever another creature dies", gain), body)) is None


# ── "Other" than what ────────────────────────────────────────────────────────


def _kept_out(rec: dict) -> list | None:
    target = _target(rec)
    return target and target["properties"]


def test_each_other_creature_behind_a_target_is_not_the_target():
    """Phalanx Tactics, as phase writes it."""
    (rec,) = test_phase_records("Phalanx Tactics")
    then = rec["abilities"][0]["sub_ability"]["effect"]["target"]
    assert then["properties"] == [
        {"type": "DistinctFrom", "reference": {"type": "ParentTarget"}}
    ]
    assert _kept_out(_spell(str(rec["oracle_text"]))) == then["properties"]


@pytest.mark.parametrize(
    ("event", "words", "read"),
    [
        (ENTERS, "Tap each other creature.", True),
        (ENTERS, "Tap another target creature.", True),
        (ANOTHER_ENTERS, "Tap each other creature.", False),
        (ENTERS, "Tap target creature. Untap another target creature.", False),
        (ENTERS, "If ~ is tapped, tap each other creature.", True),
        (ANOTHER_ENTERS, "If ~ is tapped, tap each other creature.", False),
        (ENTERS, "Create a Food token. Tap each other artifact.", False),
        (ENTERS, "Draw a card. Tap each other artifact.", True),
    ],
)
def test_other_is_other_than_the_card_where_nothing_else_was_named(event, words, read):
    assert _kept_out(_behind(event, words)) == ([{"type": "Another"}] if read else None)


# ── No body with an empty target ─────────────────────────────────────────────

CONDITIONS = """
~ has a ki counter on it; ~ has two or more +1/+1 counters on it; ~ is tapped
~ has no counters on it; ~ has exactly two ki counters on it; ~ isn't legendary
~ has two or fewer ki counters on it; ~ has flying; ~ has power 4 or greater
you've cast a spell this turn; you haven't cast a spell from your hand this turn
you've cast three or more spells this turn; an opponent cast a spell this turn
you've cast an instant or sorcery spell this turn; you control a Goblin
you control another creature; you control no creatures; you control two or fewer lands
you control a creature with a +1/+1 counter on it; you control an artifact creature
you control an artifact or enchantment; you control a Goblin or Elf creature
you have no cards in hand; you have 10 or more life; it's your turn; it's not your turn
"""
INSTRUCTIONS = """
draw a card; you gain 3 life; lose 2 life; scry 2; mill three cards; discard a card
each opponent loses 1 life; target player draws two cards; target opponent mills two cards
put a +1/+1 counter on ~; put a flying counter on up to one target creature
put a +1/+1 counter on each of up to two target creatures; sacrifice ~; transform ~
put a +1/+1 counter on each creature you control; sacrifice two lands
tap target creature; untap each land you control; tap up to two target lands
destroy target artifact or enchantment; destroy all creatures; destroy target Goblin
destroy target attacking or blocking creature; destroy target nonlegendary creature
destroy target noncreature, nonland permanent; destroy target creature without flying
destroy target creature with two or more counters on it; destroy target creature token
each opponent sacrifices a creature of their choice; ~ deals 2 damage to each opponent
~ deals 2 damage to any target; ~ deals 2 damage to target creature
~ deals 2 damage to each other creature; ~ deals 2 damage to you; exile target creature
exile target card from a graveyard; exile target creature until ~ leaves the battlefield
exile all artifacts and enchantments; return target creature to its owner's hand
return all creatures to their owners' hands; return ~ to the battlefield tapped
return target creature card from your graveyard to your hand
return target creature card from a graveyard to the battlefield under your control
target creature gets +2/+2 until end of turn; creatures you control gain vigilance until end of turn
target creature gets +1/+1 and gains flying until end of turn
enchanted creature gets +1/+1 until end of turn; create a 1/1 white Soldier creature token
create two 1/1 white Soldier creature tokens; create a tapped Powerstone token
create a 1/1 colorless Thopter artifact creature token with flying; create three Food tokens
"""
THEN_IT = (
    "exile it",
    "it gains haste until end of turn",
    "put a stun counter on it",
    "sacrifice it",
)


def _said(listing: str) -> list[str]:
    lines = listing.strip().split("\n")
    return [words.strip() for line in lines for words in line.split(";")]


def test_every_body_the_core_makes_loads():
    """Each condition and instruction of the grammar, behind an event and in a spell,
    and "it" behind each instruction, on two real cards' records: what is read loads."""
    schema = _committed_schema()
    assert schema is not None
    (spell,) = test_phase_records("Lightning Strike")
    (card,) = test_phase_records("Shatterskull Charger")
    dies = {"origin": "Battlefield", "destination": "Graveyard", "phase": None}
    said = [
        *(f"if {c}, draw a card" for c in _said(CONDITIONS)),
        *(f"if {c} or it's your turn, scry 1" for c in _said(CONDITIONS)),
        *_said(INSTRUCTIONS),
        *(f"you may {i}" for i in _said(INSTRUCTIONS)),
        *map(", then ".join, itertools.product(_said(INSTRUCTIONS), THEN_IT)),
    ]
    read = 0
    for words in said:
        whole = f"{_opens(words)}."
        first = copy.deepcopy(spell)
        first["abilities"][0].update(_parked(whole), description=whole)
        second = copy.deepcopy(card)
        event = {"mode": "ChangesZone", "valid_card": SELF, "constraint": None, **dies}
        text = f"When ~ dies, {words}."
        second["triggers"][-1].update(event, condition=None, description=text)
        second["triggers"][-1]["execute"].update(_parked(f"{words}."))
        for rec in (first, second):
            made = read_own_words(rec)
            read += made is not rec
            assert drifted_faces([made], schema) == (), words
    assert read > 250


def test_an_empty_target_is_untold_by_its_value():
    """A copy of ``UNTOLD`` is no object either."""
    told = ParseContext(last=copy.deepcopy(UNTOLD))
    assert told.it() is None
    assert sentence(told, "Exile it.") is None
    assert sentence(ParseContext(last=None), "Exile ~.") is not None


@pytest.mark.parametrize(
    "effect",
    [
        {"type": "PayCost", "cost": {"type": "Mana"}},
        {"type": "PayCost", "cost": {"type": "PayLife"}},
        {"type": "PayCost", "cost": {"type": "PayEnergy"}},
        {"type": "Mana"},
    ],
    ids=["mana paid", "life paid", "energy paid", "mana added"],
)
def test_a_payment_and_mana_name_no_object(effect):
    """A cost paid and mana added leave "it" what it was before them (CR 118.12,
    106.4)."""
    assert acted_on({"effect": effect}) is None


@pytest.mark.parametrize(
    "effect",
    [
        {"type": "PayCost", "cost": {"type": "Sacrifice"}},
        {"type": "PayCost", "cost": {"type": "TapCreatures"}},
        {"type": "PayCost", "cost": {"type": "Composite"}},
        {"type": "Mana", "target": {"type": "Typed"}},
        {"type": "PayCost", "cost": {"type": "Discard"}},
        {"type": "PayCost", "cost": {"type": "Exile"}},
    ],
    ids=[
        "a sacrifice",
        "creatures tapped",
        "a cost of several",
        "mana with a target",
        "a discard",
        "an exile",
    ],
)
def test_a_cost_that_picks_an_object_ends_it(effect):
    assert acted_on({"effect": effect}).node == UNTOLD.node


# ── Whose permanents an instruction spoke of ─────────────────────────────────


def _on(whose_it_is: str, **more: object) -> dict:
    """An instruction on the creatures of ``whose_it_is``."""
    creatures = {"type": "Typed", "type_filters": ["Creature"]}
    target = {**creatures, "controller": whose_it_is, "properties": []}
    return {"effect": {"type": "SetTapState", "target": target}, **more}


def test_that_player_is_the_one_target_whose_creatures_were_spoken_of():
    """Ember Gale's "Creatures target player controls can't block this turn"."""
    spoken = ParseContext().having_done(_on("TargetPlayer"))
    assert spoken.that_players() == "TargetPlayer"
    # and still is behind an instruction that speaks of nobody's
    assert spoken.having_done(_on("You")).that_players() == "TargetPlayer"


@pytest.mark.parametrize(
    "body",
    [
        _on("You"),
        _on("Opponent"),
        # one of each opponent's: "that player" is each of them, and only there
        _on("TargetPlayer", multi_target={"min": 0}),
        _on("TargetPlayer", repeat_for={"type": "Fixed", "value": 2}),
        _on("TargetPlayer", player_scope={"type": "All"}),
    ],
    ids=["yours", "an opponent's", "of each of several", "repeated", "done by each"],
)
def test_that_player_is_nobody_where_no_one_target_was_spoken_of(body):
    assert ParseContext().having_done(body).that_players() is None


@pytest.mark.parametrize("told", [{"chose": True}, {"event": UNTOLD}])
def test_that_player_is_nobody_where_it_may_be_another(told):
    spoken = ParseContext(**told).having_done(_on("TargetPlayer"))
    assert spoken.that_players() is None


def test_a_player_named_before_goes_first():
    named = ParseContext(player={"type": "TriggeringPlayer"})
    assert named.having_done(_on("TargetPlayer")).that_players() == "TriggeringPlayer"
