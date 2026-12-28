"""Where phase typed a sentence itself and one field of it is missing or wrong: a rule
that names the field writes it, and nothing else (``_card_ir/oracle/assembly.py``,
``WRITES_OVER``; the parser guide's rule 9)."""

import ast
import copy
import json
import re
from collections.abc import Iterator
from dataclasses import dataclass, replace
from pathlib import Path

import pytest

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.oracle import (
    assembly,
    oracle_dispatch,
    read_own_words,
    write_over_phase,
)
from mtg_utils._card_ir.oracle.assembly import (
    BODY,
    DROPPED,
    MOVED,
    TAKEN,
    TRIGGER,
    Field,
    WriteOver,
)
from mtg_utils._card_ir.oracle.context import (
    FIRST_GROUP,
    SELF,
    Named,
    ParseContext,
)
from mtg_utils._card_ir.oracle.walk import FIELDS, Place, links, next_group, places
from mtg_utils.testkit import snapshot_records, test_phase_records

#: The trees built under a test's own rules are forgotten behind it, and those the
#: process held before are handed back.
pytestmark = pytest.mark.usefixtures("no_trees")

FLYING = {"type": "WithKeyword", "value": "Flying"}
REACH = {"type": "WithKeyword", "value": "Reach"}
TAPPED = {"type": "Tapped"}
#: "Attached to" in place of "attacking": any two forms do.
WRONG = {"type": "Blocking"}

ADDS = WriteOver(("flying",), "Typed", "properties", "WithKeyword")
REPLACES = WriteOver(("attacking",), "Typed", "properties", "Attacking", ("Blocking",))


def _of(*properties: dict, controller: str | None = None) -> dict:
    return {
        "type": "Typed",
        "type_filters": ["Creature"],
        "controller": controller,
        "properties": list(properties),
    }


def _body(effect: dict, words: str | None = None, **held) -> dict:
    """A body as phase types one; ``words`` where it is an ability's head."""
    return {
        "kind": "Spell",
        "effect": effect,
        "sub_ability": None,
        "description": words,
        "condition": None,
        "duration": None,
        "optional": False,
        **held,
    }


def _destroy(target: dict, words: str | None = None, **held) -> dict:
    effect = {"type": "Destroy", "target": target, "cant_regenerate": False}
    return _body(effect, words, **held)


def _draw(words: str | None = None, **held) -> dict:
    count = {"type": "Fixed", "value": 1}
    target = {"type": "Controller"}
    return _body({"type": "Draw", "count": count, "target": target}, words, **held)


def _record(*abilities: dict) -> dict:
    said = [str(a["description"]) for a in abilities]
    return {"oracle_text": "\n".join(said), "abilities": list(abilities)}


@pytest.fixture
def declared(monkeypatch):
    """Sets the table of rules that write over phase to those of a test."""
    return lambda *rules: monkeypatch.setattr(assembly, "WRITES_OVER", rules)


def _target(rec: dict, n: int = 0) -> dict:
    return rec["abilities"][n]["effect"]["target"]


def _listed(rec: dict, *rules: WriteOver) -> list[list[str]]:
    """What a reader is told of the sentences of ``rec`` that ``rules`` leave."""
    read = [b for place in places(rec) for b in assembly.beside(place, rules)]
    return [beside.in_more for beside in read if beside.in_more]


FLIES = "Destroy target creature with flying."


def test_a_part_phase_dropped_is_added(declared):
    declared(ADDS)
    rec = _record(_destroy(_of(), FLIES))
    before = copy.deepcopy(rec)
    made = read_own_words(rec)
    assert _target(made) == _of(FLYING)
    assert rec == before
    declared()
    assert read_own_words(rec) is rec


def test_what_the_field_holds_rightly_stays_where_it_is(declared):
    declared(ADDS)
    rec = _record(_destroy(_of(TAPPED), "Destroy target tapped creature with flying."))
    assert _target(read_own_words(rec)) == _of(TAPPED, FLYING)


@pytest.mark.parametrize(
    "held",
    [_of(FLYING), _of(REACH), _of(TAPPED)],
    ids=["what the words say", "another keyword", "another property"],
)
def test_a_field_phase_filled_is_not_added_to(held, declared):
    declared(ADDS)
    rec = _record(_destroy(held, FLIES))
    assert read_own_words(rec) is rec


def test_a_wrong_form_is_replaced_and_no_other(declared):
    declared(REPLACES)
    words = "Destroy target attacking creature."
    made = read_own_words(_record(_destroy(_of(WRONG), words)))
    assert _target(made) == _of({"type": "Attacking"})
    for held in (_of(TAPPED), _of(), _of(WRONG, TAPPED)):
        rec = _record(_destroy(held, words))
        assert read_own_words(rec) is rec


@pytest.mark.parametrize(
    ("target", "held", "field"),
    [
        (_of(controller="Opponent"), {}, "Typed.controller"),
        (_of(), {"duration": "UntilEndOfTurn"}, "body.duration"),
        (_of(), {"optional": True}, "body.optional"),
        (_of(), {"multi_target": {"min": 0, "max": 1}}, "body.multi_target"),
        (_of(), {"player_scope": {"type": "All"}}, "body.player_scope"),
        (
            {**_of(), "type_filters": ["Creature", {"Non": "Artifact"}]},
            {},
            "Typed.type_filters",
        ),
    ],
)
def test_a_second_field_that_differs_stops_the_write(target, held, field, declared):
    declared(ADDS)
    rec = _record(_destroy(target, FLIES, **held))
    assert read_own_words(rec) is rec
    (place,) = places(rec)
    (read,) = assembly.beside(place, (ADDS,))
    assert read.to_write == []
    assert sorted(read.in_more) == sorted(["Typed.properties", field])


def test_a_second_part_missing_beside_the_rules_own_stops_the_write(declared):
    declared(ADDS)
    words = "Destroy target tapped creature with flying."
    rec = _record(_destroy(_of(), words))
    assert read_own_words(rec) is rec
    assert _listed(rec, ADDS) == [["Typed.properties"]]
    assert read_own_words(_record(_destroy(_of(TAPPED), words))) is not rec


@pytest.mark.parametrize(
    ("body", "field"),
    [
        # another instruction altogether, whose target is as phase has it
        (
            _body({"type": "Tap", "target": _of()}, FLIES),
            "body.effect",
        ),
        # the filter the sentence says stands inside another form
        (
            _destroy({"type": "Not", "filter": _of()}, FLIES),
            "Destroy.target",
        ),
        # one instruction more than the sentence has
        (_destroy(_of(), FLIES, sub_ability=_draw()), "body.sub_ability"),
    ],
)
def test_a_part_around_the_rules_own_is_told_too(body, field, declared):
    """The rule's field is nowhere among what differs, and the sentence is still one of
    its pattern that nobody reads: it is left, and said to be."""
    declared(ADDS)
    rec = _record(body)
    assert read_own_words(rec) is rec
    ((told, *_more),) = _listed(rec, ADDS)
    assert told == field


# invariant: what phase has rightly is no work for a reader
def test_an_instruction_more_is_not_told_where_phase_has_the_form(declared):
    declared(ADDS)
    rec = _record(_destroy(_of(FLYING), FLIES, sub_ability=_draw()))
    assert read_own_words(rec) is rec
    assert _listed(rec, ADDS) == []


def _artifact(kind: str = "Artifact", controller: str = "You") -> dict:
    """What "if you control an artifact" asks for."""
    held = _of({"type": "InZone", "zone": "Battlefield"}, controller=controller)
    return {**held, "type_filters": [kind]}


# invariant: a line writes no form whose other fields differ
@pytest.mark.parametrize(
    ("typed", "more"),
    [
        (_artifact(), None),
        (_artifact("Creature"), ["body.condition", "body.condition.filter"]),
        (
            _artifact(controller="Opponent"),
            ["body.condition", "body.condition.filter"],
        ),
    ],
    ids=["the same filter", "another kind", "another player"],
)
def test_what_two_forms_share_has_to_agree(typed, more, declared):
    """One form asks for "an artifact you control", the other counts them: the filter
    stands deeper in the second, and is the same question."""
    rule = WriteOver(("if",), BODY, "condition", "QuantityCheck", ("ControlsType",))
    declared(rule)
    held = {"type": "ControlsType", "filter": typed}
    words = "Draw a card if you control an artifact."
    rec = _record(_draw(words, condition=held))
    made = read_own_words(rec)
    assert (made is rec) == (more is not None)
    assert _listed(rec, rule) == ([more] if more else [])


def test_a_wrong_form_inside_another_is_not_the_wrong_form(declared):
    """Hunter's Talent: phase asks both for the Class's third level and for the
    creature. The words say the second alone: an ability printed with a level is there
    from that level on (CR 717.2, 107.16a), and a rule that wrote over the whole would
    give the draw at level 1."""
    rule = WriteOver(
        ("power",), TRIGGER, "condition", "ControlsType", ("ControlsType",)
    )
    declared(rule)
    (rec,) = test_phase_records("Hunter's Talent")
    asked = rec["triggers"][2]["condition"]
    assert [held["type"] for held in asked["conditions"]] == [
        "ClassLevelGE",
        "ControlsType",
    ]
    assert read_own_words(rec) is rec
    assert _listed(rec, rule) == [["trigger.condition"]]


@pytest.mark.parametrize(
    ("turn", "written"), [("your turn", True), ("not your turn", False)]
)
def test_what_a_rule_replaces_by_is_the_form_it_names_too(turn, written, declared):
    """The line knows "if it's your turn": a "not" around it is one thing more."""
    rule = WriteOver(("turn",), BODY, "condition", "IsYourTurn", ("WasCast",))
    declared(rule)
    words = f"Draw a card if it's {turn}."
    rec = _record(_draw(words, condition={"type": "WasCast"}))
    assert (read_own_words(rec) is not rec) == written
    assert _listed(rec, rule) == ([] if written else [["body.condition"]])


# ── A form that stands in several fields ─────────────────────────────────────

OPPONENTS = {"type": "PlayerCount", "filter": {"type": "Opponent"}}
#: "For each opponent" said as a repeat, and the same said by how many targets there are.
REPEATED = {"type": "Ref", "qty": OPPONENTS}
WHOSE = Field("Typed", "controller", "TargetPlayer", ("You",))
HOW_MANY = Field("multi_target", "max", "Ref", ("Fixed",))
NO_REPEAT = Field(BODY, "repeat_for", MOVED, ("Ref",))
OF_EACH_ONE = WriteOver(("opponent",), **vars(WHOSE), beside=(HOW_MANY, NO_REPEAT))
ONE_OF_EACH = (
    "For each opponent, destroy up to one target creature that player controls."
)


def _one_of_each(**held) -> dict:
    """``ONE_OF_EACH`` as phase mistypes a choice for each opponent."""
    wrong = {
        "multi_target": {"min": 0, "max": {"type": "Fixed", "value": 1}},
        "repeat_for": REPEATED,
        "repeat_timing": "SimultaneousInstances",
    }
    target = _of(controller=held.pop("controller", "You"))
    return _record(_destroy(target, ONE_OF_EACH, **{**wrong, **held}))


def test_a_form_in_several_fields_is_written_whole(declared):
    declared(OF_EACH_ONE)
    rec = _one_of_each()
    (made,) = read_own_words(rec)["abilities"]
    assert made["effect"]["target"] == _of(controller="TargetPlayer")
    assert made["multi_target"] == {"min": 0, "max": REPEATED}
    assert not {"repeat_for", "repeat_timing"} & made.keys()
    (was,) = rec["abilities"]
    written = {"effect", "multi_target", "repeat_for", "repeat_timing"}
    assert {n: v for n, v in made.items() if n not in written} == {
        n: v for n, v in was.items() if n not in written
    }


@pytest.mark.parametrize(
    "right",
    [
        {"controller": "TargetPlayer"},
        {"multi_target": {"min": 0, "max": REPEATED}},
        {"repeat_for": None, "repeat_timing": None},
        {"repeat_for": None},
    ],
    ids=["whose", "how many", "no repeat", "the timing of no repeat"],
)
def test_a_form_that_is_right_in_one_field_is_not_written(right, declared):
    """What phase has in the others is then no misread of the one this line knows."""
    declared(OF_EACH_ONE)
    rec = _one_of_each(**right)
    assert read_own_words(rec) is rec
    assert _listed(rec, OF_EACH_ONE)


@pytest.mark.parametrize(
    "repeat",
    [
        {"type": "Ref", "qty": {**OPPONENTS, "filter": {"type": "All"}}},
        {"type": "Ref", "qty": {"type": "Variable", "name": "X"}},
        {"type": "Fixed", "value": 2},
    ],
    ids=["each player", "another number", "another form"],
)
# invariant: no part goes out unless it is said elsewhere
def test_a_part_goes_out_only_where_another_field_says_it(repeat, declared):
    """Taken out without that, what phase says there would be lost."""
    declared(OF_EACH_ONE)
    rec = _one_of_each(repeat_for=repeat)
    assert read_own_words(rec) is rec
    assert "body.repeat_for" in _listed(rec, OF_EACH_ONE)[0]


# invariant: no part goes out unless the line says it elsewhere
def test_a_part_that_no_field_of_the_line_says_stays(declared):
    """The same two values, and a line that does not write how many: the repeat has
    moved nowhere this line knows of."""
    line = WriteOver(("opponent",), **vars(WHOSE), beside=(NO_REPEAT,))
    declared(line)
    rec = _one_of_each()
    assert read_own_words(rec) is rec


# invariant: nothing beside the fields of the line may differ
@pytest.mark.parametrize(
    "more", [{"duration": "UntilEndOfTurn"}, {"optional": True}, {"min": 1}]
)
def test_a_field_beside_the_form_stops_the_write(more, declared):
    declared(OF_EACH_ONE)
    if "min" in more:
        more = {"multi_target": {"max": {"type": "Fixed", "value": 1}, **more}}
    rec = _one_of_each(**more)
    assert read_own_words(rec) is rec


# invariant: two faults that no one line names are left
def test_two_lines_do_not_share_a_sentence(declared):
    """Each names one of the two fields that are wrong here, and writes where the other
    is right."""
    whose = WriteOver(("creature",), **vars(WHOSE))
    how_many = WriteOver(("creature",), **vars(HOW_MANY))
    declared(whose, how_many)
    rec = _one_of_each(repeat_for=None, repeat_timing=None)
    assert read_own_words(rec) is rec
    for right in (
        {"controller": "TargetPlayer"},
        {"multi_target": {"min": 0, "max": REPEATED}},
    ):
        one = _one_of_each(repeat_for=None, repeat_timing=None, **right)
        assert read_own_words(one) is not one


def test_a_reader_is_told_by_any_field_of_the_line():
    """The fault is in the second field the line names."""
    line = WriteOver(("opponent",), **vars(NO_REPEAT), beside=(HOW_MANY,))
    rec = _one_of_each(controller="TargetPlayer", optional=True)
    ((*told,),) = _listed(rec, line)
    assert "multi_target.max" in told


# ── Whose words they are ─────────────────────────────────────────────────────


def _own_words(name: str, held: str) -> list[bool]:
    (rec,) = test_phase_records(name)
    return [place.own for place in places({held: rec[held]})]


UNTAPS = WriteOver(("untap",), BODY, "effect", "SetTapState", ("Draw",))
CREATES = WriteOver(("create",), BODY, "effect", "Token", ("ChangeZone",))


@pytest.mark.parametrize(
    ("name", "rule", "held", "own"),
    [
        # cycling (CR 702.29a) beside "{T}: Untap another target permanent."
        ("Vizier of Tumbling Sands", UNTAPS, "abilities", [True, False]),
        # unearth (CR 702.84a) beside "When ~ enters, create a ... Soldier ..."
        ("Scrapwork Cohort", CREATES, "abilities", [False, False, False]),
    ],
)
def test_an_ability_without_words_is_laid_beside_nothing(
    name, rule, held, own, declared
):
    """Phase writes a keyword's ability without its words. The card's first line is
    another ability's."""
    assert _own_words(name, held) == own
    declared(rule)
    (rec,) = test_phase_records(name)
    assert read_own_words(rec) is rec
    assert _listed(rec, rule) == []


def test_cycling_does_not_wait_for_another_abilitys_condition(declared):
    declared(WriteOver(("if",), BODY, "condition", "QuantityCheck"))
    (vizier,) = test_phase_records("Vizier of Tumbling Sands")
    (cycling,) = (
        node for node in vizier["abilities"] if node["effect"]["type"] == "Draw"
    )
    words = "{T}: Draw a card if you control an artifact."
    tap = _draw(words, cost={"type": "Tap"}, kind="Activated")
    rec = {"oracle_text": f"{words}\nCycling {{1}}{{U}}", "abilities": [tap, cycling]}
    first, second = read_own_words(rec)["abilities"]
    assert first["condition"]["type"] == "QuantityCheck"
    assert second == cycling


def test_what_stands_behind_a_delayed_trigger_is_laid_beside_nothing(declared):
    """Its words are the whole ability's, and which sentence is its own is not told."""
    declared(ADDS)
    later = "At the beginning of the next end step, destroy target creature."
    effect = {"type": "CreateDelayedTrigger", "effect": _destroy(_of())}
    then = _body(effect, sub_link="SequentialSibling")
    rec = _record(_destroy(_of(FLYING), f"{FLIES} {later}", sub_ability=then))
    assert [place.own for place in places(rec)] == [True, False]
    assert read_own_words(rec) is rec
    # its first sentence is the first body's, and is written there
    rec["abilities"][0]["effect"]["target"] = _of()
    made = read_own_words(rec)["abilities"][0]
    assert made["effect"]["target"] == _of(FLYING)
    assert made["sub_ability"] == then


def test_a_modes_words_are_its_own():
    (rec,) = test_phase_records("Concord with the Kami")
    (_choice, *modes) = places(rec)
    assert [mode.own for mode in modes] == [True, True, True]
    assert all(mode.words != rec["oracle_text"] for mode in modes)


def test_a_sentence_without_the_rules_word_is_not_looked_at(declared):
    """Another sentence of the ability holds it."""
    declared(ADDS)
    second = _destroy(_of(FLYING), sub_link="SequentialSibling")
    words = "Destroy target creature with reach."
    rec = _record(_destroy(_of(), f"{words} {FLIES}", sub_ability=second))
    assert read_own_words(rec) is rec
    assert _listed(rec, ADDS) == []


def test_a_neighbours_node_stays_as_it_is(declared):
    """The sentence in front, the one behind and a third nobody reads."""
    declared(ADDS)
    words = f"Draw a card. {FLIES} Draw a card."
    last = _draw(sub_link="SequentialSibling")
    second = _destroy(_of(), sub_link="SequentialSibling", sub_ability=last)
    rec = _record(_draw(words, sub_ability=second))
    made = read_own_words(rec)
    (head,), (was,) = made["abilities"], rec["abilities"]
    body, before = head.pop("sub_ability"), was.pop("sub_ability")
    assert body["effect"]["target"] == _of(FLYING)
    assert json.dumps(head) == json.dumps(was)
    assert json.dumps(body["sub_ability"]) == json.dumps(before["sub_ability"])
    body["effect"]["target"] = _of()
    assert json.dumps(body) == json.dumps(before)


@pytest.mark.parametrize(
    ("words", "bodies"),
    [
        (f"Draw a card. Investigate. {FLIES}", 1),
        (f"Draw a card. {FLIES}", 2),
    ],
    ids=["a sentence with no body", "a body with no sentence"],
)
def test_a_body_whose_sentence_is_not_told_is_left(words, bodies, declared):
    declared(ADDS)
    said = _destroy(_of(), sub_link="SequentialSibling")
    for _ in range(bodies - 1):
        said = {**said, "sub_ability": copy.deepcopy(said)}
    rec = _record(_draw(words, sub_ability=said))
    assert read_own_words(rec) is rec


def test_the_place_that_was_read_is_written_alone(declared):
    """One sentence on two abilities: phase typed it rightly in the second, and in the
    third the node differs in more."""
    declared(ADDS)
    third = _destroy(_of(controller="You"), FLIES)
    rec = _record(_destroy(_of(), FLIES), _destroy(_of(FLYING), FLIES), third)
    made = read_own_words(rec)["abilities"]
    assert made[0]["effect"]["target"] == _of(FLYING)
    assert made[1:] == rec["abilities"][1:]


def test_a_sentence_with_a_word_left_is_not_written(declared):
    declared(ADDS)
    words = "Destroy target creature with flying unless its controller pays {2}."
    rec = _record(_destroy(_of(), words))
    assert read_own_words(rec) is rec


IF = "if you control an artifact, draw a card."


def _attacks(**held) -> dict:
    said = f"Whenever ~ attacks, {IF}"
    trig = {
        "mode": "Attacks",
        "execute": _draw(),
        "valid_card": {"type": "SelfRef"},
        "description": said,
        "constraint": None,
        "condition": None,
        "optional": False,
        **held,
    }
    return {"oracle_text": said, "triggers": [trig]}


def test_the_triggers_own_condition_is_a_field_too(declared):
    declared(WriteOver(("if",), TRIGGER, "condition", "ControlsType"))
    (trig,) = read_own_words(_attacks())["triggers"]
    assert trig["condition"]["type"] == "ControlsType"
    assert trig["execute"] == _draw()
    held = _attacks(condition={"type": "WasCast"})
    assert read_own_words(held) is held


def test_an_instructions_condition_is_a_field_of_its_body(declared):
    declared(WriteOver(("if",), BODY, "condition", "QuantityCheck"))
    rec = _record(_draw("Draw a card if you control an artifact."))
    made = read_own_words(rec)["abilities"][0]
    assert made["condition"]["type"] == "QuantityCheck"
    assert {**made, "condition": None} == rec["abilities"][0]


def test_a_condition_kept_on_the_trigger_is_not_written_twice(declared):
    """The words set it behind the instruction, phase before the ability."""
    rule = WriteOver(("if",), BODY, "condition", "QuantityCheck")
    declared(rule)
    words = "Whenever ~ attacks, draw a card if you control an artifact."
    kept = {"type": "ControlsType", "filter": _artifact()}
    rec, dropped = _attacks(condition=kept), _attacks()
    for held in (rec, dropped):
        held["triggers"][0]["description"] = held["oracle_text"] = words
    assert read_own_words(rec) is rec
    assert _listed(rec, rule) == [["body.condition", "trigger.condition"]]
    (trig,) = read_own_words(dropped)["triggers"]
    assert trig["execute"]["condition"]["type"] == "QuantityCheck"


@pytest.mark.parametrize(
    ("condition", "form"),
    [
        ("If you do", "EffectOutcome"),
        ("If you control a creature", "QuantityCheck"),
    ],
)
def test_a_later_sentences_if_is_not_the_triggers(condition, form, declared):
    """The event has an "if" of its own (CR 603.4), and phase holds that."""
    declared(WriteOver(("if",), BODY, "condition", form))
    words = (
        "Whenever ~ attacks, if you control an artifact, you may draw a card. "
        f"{condition}, discard a card."
    )
    discard = {"type": "Discard", "count": {"type": "Fixed", "value": 1}}
    discard["target"] = {"type": "Controller"}
    then = _body(discard, sub_link="SequentialSibling")
    rec = _attacks(
        condition={"type": "ControlsType", "filter": _artifact()}, optional=True
    )
    (trig,) = rec["triggers"]
    trig["execute"] = {**trig["execute"], "optional": True, "sub_ability": then}
    trig["description"] = rec["oracle_text"] = words
    (made,) = read_own_words(rec)["triggers"]
    assert made["condition"] == trig["condition"]
    assert made["execute"]["sub_ability"]["condition"]["type"] == form


def test_the_player_phase_chose_keeps_the_number_phase_gave(declared):
    """Phelddagrif chooses a player in each of its abilities, and phase counts them card
    by card: the second has the second number."""
    declared(WriteOver(("if",), BODY, "condition", "QuantityCheck"))
    (rec,) = copy.deepcopy(test_phase_records("Phelddagrif"))
    second = rec["abilities"][1]
    (_flies, gains) = _bodies(second)
    assert gains["declares_chosen_group"] == FIRST_GROUP + 1
    words = second["description"].removesuffix(".") + " if you control an artifact."
    second["description"] = rec["oracle_text"] = words
    (_flies, made) = _bodies(read_own_words(rec)["abilities"][1])
    assert made["condition"]["type"] == "QuantityCheck"
    assert {**made, "condition": None} == {**gains, "condition": None}


# ── The rules that write over phase ──────────────────────────────────────────


def _changed(name: str) -> list[tuple[str, dict, dict]]:
    """Each ability or trigger of ``name`` our parser changes, before and after."""
    out = []
    for rec in test_phase_records(name):
        made = read_own_words(rec)
        for held in FIELDS:
            pairs = zip(rec.get(held) or (), made.get(held) or (), strict=True)
            out += [(held, a, b) for a, b in pairs if a != b]
    return out


def _bodies(node: dict) -> list[dict]:
    return [*links(node.get("execute") or node)]


@pytest.mark.parametrize(
    ("name", "was", "types", "properties"),
    [
        ("Lethal Throwdown", None, ["Creature"], [{"type": "Modified"}]),
        ("Thallid Omnivore", "ZoneChangedThisWay", [{"Subtype": "Saproling"}], []),
        ("Boneyard Desecrator", "ZoneChangedThisWay", None, []),
    ],
)
def test_a_condition_on_what_the_cost_sacrificed(name, was, types, properties):
    """The one phase dropped is added; the two it asked of the instruction before,
    which moved nothing, are asked of the cost (CR 608.2k)."""
    ((_held, before, after),) = _changed(name)
    old, new = _bodies(before)[1], _bodies(after)[1]
    assert (old["condition"] or {}).get("type") == was
    assert new["condition"]["type"] == "CostPaidObjectMatchesFilter"
    asked = new["condition"]["filter"]
    kinds = types or [
        {
            "AnyOf": [
                {"Subtype": kind}
                for kind in ("Assassin", "Mercenary", "Pirate", "Rogue", "Warlock")
            ]
        }
    ]
    assert (asked["type_filters"], asked["properties"]) == (kinds, properties)
    assert {**new, "condition": None} == {**old, "condition": None}
    assert _bodies(after)[0]["effect"] == _bodies(before)[0]["effect"]


def _sacrificing(condition: str, *, cost: str = "Sacrifice") -> dict:
    words = f"{{1}}, Sacrifice another creature: Draw a card. {condition}, scry 1."
    scry = {"type": "Scry", "count": {"type": "Fixed", "value": 1}}
    scry["target"] = {"type": "Controller"}
    then = _body(scry, sub_link="SequentialSibling")
    paid = {"type": cost, "target": _of({"type": "Another"}), "count": 1}
    return _record(_draw(words, cost=paid, sub_ability=then, kind="Activated"))


@pytest.mark.parametrize(
    ("condition", "read"),
    [
        ("If a Saproling was sacrificed this way", True),
        ("If the modified creature was sacrificed", True),
        ("If a Saproling was sacrificed this turn", False),
        ("If a Saproling wasn't sacrificed this way", False),
        ("If two Saprolings were sacrificed this way", False),
        ("If another creature was sacrificed this way", False),
        ("If a Saproling was exiled this way", False),
        ("Unless a Saproling was sacrificed this way", False),
    ],
)
def test_which_question_is_asked_of_the_cost(condition, read):
    rec = _sacrificing(condition)
    assert (read_own_words(rec) is not rec) == read


def test_a_wrong_question_with_a_wrong_filter_too_is_left():
    """Thallid Omnivore, had phase asked for an opponent's Goblin as well."""
    (rec,) = test_phase_records("Thallid Omnivore")
    asked = _bodies(rec["abilities"][0])[1]["condition"]["filter"]
    assert asked["type_filters"] == [{"Subtype": "Saproling"}]
    for name, value in (
        ("type_filters", [{"Subtype": "Goblin"}]),
        ("controller", "Opponent"),
    ):
        spoiled = copy.deepcopy(rec)
        _bodies(spoiled["abilities"][0])[1]["condition"]["filter"][name] = value
        assert read_own_words(spoiled) is spoiled
        told = ["body.condition", "body.condition.filter"]
        assert _listed(spoiled, *assembly.WRITES_OVER) == [told]


# invariant: a line asks nothing of a cost
def test_nothing_is_asked_of_a_cost_that_sacrificed_nothing():
    said = "If a Saproling was sacrificed this way"
    tapped = _sacrificing(said, cost="Tap")
    assert read_own_words(tapped) is tapped
    typed = _sacrificing(said)
    typed["abilities"][0]["sub_ability"]["condition"] = {"type": "AdditionalCostPaid"}
    assert read_own_words(typed) is typed  # phase holds another condition there
    # the instruction in front sacrificed one too: which of the two is not told
    twice = _sacrificing(said)
    words = twice["abilities"][0]["description"]
    head = twice["abilities"][0]
    head["effect"] = {"type": "Sacrifice", "target": _of(), "count": 1}
    head["description"] = words.replace("Draw a card", "Sacrifice a creature")
    assert read_own_words(twice) is twice


def _properties(node: object) -> list[dict]:
    """Each attachment a node of ``node`` is asked for."""
    if isinstance(node, list):
        return [found for held in node for found in _properties(held)]
    if not isinstance(node, dict):
        return []
    asked = node.get("type") in ("HasAttachment", "EnchantedBy", "EquippedBy")
    return ([node] if asked else []) + _properties([*node.values()])


AURA = {"type": "HasAttachment", "kind": "Aura"}
EQUIPMENT = {"type": "HasAttachment", "kind": "Equipment"}


@pytest.mark.parametrize(
    ("name", "has"),
    [
        ("Cut the Earthly Bond", AURA),
        ("Estrid, the Masked", AURA),
        ("Feast of Dreams", AURA),
        ("Nyx Herald", AURA),
        ("Preston Garvey, Minuteman", AURA),
        ("Ramses Overdark", AURA),
        ("Venomous Vines", AURA),
    ],
)
def test_any_enchanted_creature_is_not_the_one_this_card_enchants(name, has):
    """None of these cards is attached to anything: phase asks for a creature it is
    attached to, the words for any with an Aura (CR 303.4b)."""
    ((_held, before, after),) = _changed(name)
    assert _properties(before)[0]["type"] == "EnchantedBy"
    assert _properties(after) == [has]


#: The line that waits until the links' boosts read a pick narrowed by this form.
EQUIPPED = WriteOver(
    ("equipped",), "Typed", "properties", "HasAttachment", ("EquippedBy",)
)


@pytest.mark.parametrize("name", ["Dáin Ironfoot", "Item Shopkeep"])
def test_any_equipped_creature_waits_for_its_reader(name, declared):
    assert not _changed(name)
    declared(EQUIPPED)
    ((_held, before, after),) = _changed(name)
    assert _properties(before)[0]["type"] == "EquippedBy"
    assert _properties(after) == [EQUIPMENT]


# invariant: a line writes one field, and a second that differs is told
def test_equipped_creatures_of_yours_differ_in_two_parts(declared):
    """Resistance Reunited: phase read "equipped creature" for "Equipped creatures you
    control", so whose they are is missing too, and a line writes one field."""
    declared(EQUIPPED)
    assert not _changed("Resistance Reunited")
    (rec,) = test_phase_records("Resistance Reunited")
    assert _listed(rec, EQUIPPED) == [["Typed.controller", "Typed.properties"]]


def test_an_enchantment_creature_is_not_asked_to_be_enchanted():
    """Feast of Dreams: "enchanted creature or enchantment creature" are two kinds."""
    ((_held, _before, after),) = _changed("Feast of Dreams")
    first, second = after["effect"]["target"]["filters"]
    assert (first["properties"], second["properties"]) == ([AURA], [])


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("Destroy target enchanted creature.", True),
        ("Destroy enchanted creature.", False),
        ("Destroy target creature enchanted player controls.", False),
        ("Destroy target creature that's enchanted.", False),
        ("Destroy each enchanted creature.", True),
        ("Destroy each enchanted creature and planeswalker.", False),
    ],
)
def test_which_enchanted_creature_is_any(words, read):
    each = "each" in words
    rec = _record(_destroy(_of({"type": "EnchantedBy"}), words))
    rec["abilities"][0]["effect"]["type"] = "DestroyAll" if each else "Destroy"
    made = read_own_words(rec)
    assert (made is not rec) == read
    if read:
        assert _target(made)["properties"] == [AURA]


# ── What a line of the table is ──────────────────────────────────────────────

#: The fields that hold a whole instruction, or the chain of them: no ONE field.
WHOLE = {"effect", "sub_ability", "else_ability", "mode_abilities"}
#: The least cards that show a pattern by themselves, each of them read.
CARDS_OF_A_PATTERN = 3
#: How a line's comment gives them, counted by ``oracle_run.py`` with the line alone.
COUNTED = re.compile(r"\b(\d+) cards? of the pool \(\d{4}-\d\d-\d\d\)")


def _of_the_grammar() -> set[str]:
    """Every literal of the grammar's own files, its words as ``of_words`` compares
    them."""
    home = Path(assembly.__file__).parent
    files = [*home.glob("oracle_*.py"), *home.glob("oracle_effect/*.py")]
    nodes = [node for f in files for node in ast.walk(ast.parse(f.read_text()))]
    said = {str(node.value) for node in nodes if isinstance(node, ast.Constant)}
    return {" ".join(map(comb.norm_word, words.split())) for words in said}


def _faults(line: WriteOver, comment: str) -> list[str]:
    """What is wrong with ``line`` and the comment above it."""
    names = [n for part in line.parts for n in (part.node, part.field, *part.over)]
    names += [part.writes for part in line.parts]
    said = COUNTED.search(comment)
    faults = {
        "a whole instruction is no one field": any(
            p.field in WHOLE for p in line.parts
        ),
        "a word is one word in small letters": not line.words
        or any(
            re.fullmatch(r"[a-z]+", word) is None
            for words in line.words
            for word in ([words] if isinstance(words, str) else words)
        ),
        "words that stand together are the grammar's own": any(
            " ".join(few) not in _of_the_grammar()
            for few in line.words
            if not isinstance(few, str)
        ),
        "a form's name is one word": any(len(name.split()) != 1 for name in names),
        "no count of the pool's cards with its day": said is None,
        "a pattern is seen in three cards": said is not None
        and int(said[1]) < CARDS_OF_A_PATTERN,
    }
    return [fault for fault, holds in faults.items() if holds]


def _table() -> list[tuple[WriteOver, str]]:
    """Each line of the table with the comment above it."""
    source = Path(assembly.__file__).read_text()
    (held,) = (
        node.value
        for node in ast.parse(source).body
        if isinstance(node, ast.AnnAssign)
        and isinstance(node.target, ast.Name)
        and node.target.id == "WRITES_OVER"
    )
    assert isinstance(held, ast.Tuple)
    lines, out = source.splitlines(), []
    for node, line in zip(held.elts, assembly.WRITES_OVER, strict=True):
        above, n = [], node.lineno - 2
        while lines[n].strip().startswith("#"):
            above.insert(0, lines[n].strip("# "))
            n -= 1
        out.append((line, " ".join(above)))
    return out


@dataclass(frozen=True)
class Typed:
    """A sentence or a line of a card of the snapshot, phase's raw bodies for it (of a
    line: its nodes, each under the list it stands in), and where our reading differs
    from them: ``None`` where our grammar does not read it whole."""

    card: str
    words: str
    bodies: list[dict]
    differ: list[assembly.Difference] | None

    def printed_for(self, line: WriteOver) -> bool:
        return assembly.of_words((line,), self.words) != ()

    def written_by(self, line: WriteOver) -> bool:
        """Whether ``line`` writes here, its words not asked."""
        read = assembly.Beside(self.words, (line,), self.differ or [])
        return read.to_write != []


def _typed(name: str, rec: dict) -> Iterator[Typed]:
    """Each sentence of ``rec`` that phase typed, whatever its words."""
    any_line = (ADDS,)
    for held in places(rec):
        place = replace(held, group=next_group(rec))
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(assembly, "of_words", lambda rules, _words: rules)
            read = {b.words: b.differ for b in assembly.beside(place, any_line)}
        for span, _front, bodies in assembly._sentences(place):
            words = place.words[slice(*span)]
            yield Typed(name, words, _with_its_trigger(place, bodies), read.get(words))
    for line in oracle_dispatch.lines(rec):
        whole = oracle_dispatch.read_line(line.words)
        differ = None if whole is None else oracle_dispatch.compared(line, whole)
        yield Typed(name, line.words, _listed_nodes(line), differ)


def _with_its_trigger(place: Place, bodies: list[dict]) -> list[dict]:
    """``bodies``, the first by the trigger that does it where one does: a field of the
    trigger's own is a part of what the sentence says too ("unless", "if")."""
    trig = place.trig
    return [trig if trig and body is place.head else body for body in bodies]


def _listed_nodes(line: oracle_dispatch.Line) -> list[dict]:
    """Phase's nodes for ``line``, each under the name of its list."""
    return [{where: [node]} for where, node in line.nodes]


@pytest.fixture(scope="module")
def typed() -> list[Typed]:
    """Every sentence phase typed on a card of the snapshot, read once for this file."""
    return [
        said
        for card in snapshot_records()
        for rec in test_phase_records(card["name"])
        for said in _typed(card["name"], rec)
    ]


def _alone(line: WriteOver, typed: list[Typed], *, by_words: bool = True) -> set[str]:
    """The cards ``line`` changes where it stands alone; without ``by_words``, those it
    would change with its words taken off."""
    return {
        said.card
        for said in typed
        if said.written_by(line) and (not by_words or said.printed_for(line))
    }


def _of_few(line: WriteOver) -> "OfFew":
    """The cards of a line under three: by its first word, or by the form it writes
    where another line has the same word."""
    return OF_FEW.get((line.words[0], line.writes)) or OF_FEW[line.words[0]]


def _is_of_few(line: WriteOver, typed: list[Typed]) -> bool:
    """Whether the laws of a line under three cards bind ``line``: by the cards it
    changes, whatever its comment says of them."""
    few = len(_alone(line, typed)) < CARDS_OF_A_PATTERN
    return few or bool(line.beside)


# invariant: every line of the table keeps the laws
@pytest.mark.parametrize(
    ("line", "comment"), _table(), ids=lambda held: str(getattr(held, "words", "")[:1])
)
def test_a_line_of_the_table_is_a_pattern(line, comment, typed, declared):
    faults = _faults(line, comment)
    if _is_of_few(line, typed):
        faults = [fault for fault in faults if "three cards" not in fault]
        assert _breaks(line, typed, _of_few(line)) == []
    assert faults == []
    declared(line)
    cards = _alone(line, typed)
    assert cards
    for name in cards:
        recs = copy.deepcopy(test_phase_records(name))
        assert sum(write_over_phase(rec) for rec in recs)


FAIR = WriteOver(
    ("sacrificed",), BODY, "condition", "CostPaidObjectMatchesFilter", (DROPPED,)
)
SEEN = "3 cards of the pool (2026-12-24)"


def _line(**other) -> WriteOver:
    return WriteOver(**{**vars(FAIR), **other})


@pytest.mark.parametrize(
    ("line", "comment", "fault"),
    [
        *(
            (_line(field=field), SEEN, "a whole instruction is no one field")
            for field in sorted(WHOLE)
        ),
        (
            _line(beside=(Field(BODY, "effect", "Draw", ("Token",)),)),
            SEEN,
            "a whole instruction is no one field",
        ),
        (_line(words=()), SEEN, "a word is one word in small letters"),
        *(
            (_line(words=("if", words)), SEEN, "a word is one word in small letters")
            for words in ("sacrificed this way", "Sacrificed", "")
        ),
        *(
            (_line(**{name: value}), SEEN, "a form's name is one word")
            for name, value in (
                ("writes", "destroy target creature"),
                ("over", ("ZoneChangedThisWay", "target creature")),
                ("beside", (Field(BODY, "duration", "until end of turn"),)),
            )
        ),
        (
            _line(words=(("a", "saproling", "was", "sacrificed"),)),
            SEEN,
            "words that stand together are the grammar's own",
        ),
        (FAIR, "", "no count of the pool's cards with its day"),
        (FAIR, "3 cards of the pool", "no count of the pool's cards with its day"),
        (FAIR, SEEN.replace("3", "2"), "a pattern is seen in three cards"),
    ],
)
def test_a_bad_line_is_told_by_its_fault(line, comment, fault):
    assert _faults(FAIR, SEEN) == []
    assert _faults(line, comment) == [fault]


@pytest.mark.parametrize(
    ("words", "stand"),
    [
        ("Tap each creature that player controls.", True),
        ("That player controls it.", True),
        ("That creature's controller is the player.", False),
        ("Tap a creature the player controls, then that one.", False),
        ("That player no longer controls it.", False),
        ("Tap each creature that player controls or controlled.", True),
    ],
)
def test_a_few_words_stand_together_and_in_their_order(words, stand):
    line = WriteOver((("that", "player", "controls"),), **vars(WHOSE))
    assert _faults(line, SEEN) == []
    assert bool(assembly.of_words((line,), words)) == stand
    assert assembly.of_words((replace(line, words=("tap", *line.words)),), "Tap it.")


@pytest.mark.parametrize(
    "line",
    [
        WriteOver(("zeppelin",), BODY, "duration", "UntilEndOfTurn"),
        _line(words=("saproling",), over=("QuantityCheck",)),
        _line(writes="type", over=("QuantityCheck", "And", "Not")),
    ],
    ids=["a word nobody prints", "a wrong form nobody has", "a name of no form"],
)
# invariant: what such a line changes is still nothing
def test_a_line_no_card_needs_is_told(line, typed):
    """It is no line of the table's: standing alone it changes no card."""
    assert _faults(line, SEEN) == []
    assert not _alone(line, typed)


# ── A line under three cards ─────────────────────────────────────────────────
#
# Three cards, each of them read, show that phase is wrong where a line writes. A line
# that changes fewer, or that writes a form in several fields, shows it by its words and
# by phase's own records.

#: What such a line may take a field's value for: what phase writes for want of a better
#: ("you", the event's object, one). ``ParentTarget`` is not among them: it is phase's
#: word for "it" and "that creature", and an empty field is no fault either.
DEFAULTS = {"You", "TriggeringSource", "Fixed"}
#: And what a part that has MOVED was: an amount.
HAS_MOVED = {"Ref"}
#: And what a part was TAKEN for: "this turn" for how long, and by its first field
#: what is paid, of an "unless" that stands in quotes.
HAS_TAKEN = {"UntilEndOfTurn", "cost"}
#: The witnesses a form needs beside the cards that are changed.
WITNESSES = 2


@dataclass(frozen=True)
class OfFew:
    """The cards of a line under three, each read. ``changed``: what a test of its own
    below says of each. The others print the line's words and hold its wrong forms, all
    in one instruction, and it leaves them alone: ``right``, where the words say just
    what phase has, and ``misread``, where phase is wrong and our grammar does not read
    the sentence yet, or another line writes it."""

    changed: frozenset[str]
    right: frozenset[str] = frozenset()
    misread: frozenset[str] = frozenset()


def _nodes(node: object, at: str) -> Iterator[tuple[tuple[str, ...], dict]]:
    """Every node under ``node`` with the names a rule may call it by, as
    ``Difference.names`` has them. Of a body, what its own words say."""
    if isinstance(node, list):
        for held in node:
            yield from _nodes(held, at)
    if not isinstance(node, dict):
        return
    kind = node.get("type")
    yield (kind, at) if isinstance(kind, str) else (at,), node
    for name, held in node.items():
        if at != BODY or name not in assembly._ASIDE_OF_A_BODY:
            yield from _nodes(held, name)


def _own_nodes(body: dict) -> Iterator[tuple[tuple[str, ...], dict]]:
    """The nodes of a body, or of a trigger its own fields and those of what it does: its
    event is said by other words."""
    if "execute" not in body:
        yield from _nodes(body, BODY)
        return
    yield (TRIGGER,), body
    yield from _nodes(body["execute"], BODY)


def _in_field(part: Field, body: dict) -> list[object]:
    """What ``body`` holds in the field of ``part``."""
    held = [n.get(part.field) for names, n in _own_nodes(body) if part.node in names]
    each = [
        v for value in held for v in (value if isinstance(value, list) else [value])
    ]
    return [value for value in each if not assembly._at_rest(value)]


def _is_there(part: Field, body: dict) -> bool:
    """Whether ``body`` has a node the field of ``part`` could stand on."""
    return any(part.node in names for names, _node in _own_nodes(body))


def _holds_wrong(part: Field, body: dict) -> bool:
    """Whether ``body`` holds a wrong form in the field of ``part``. A part that was
    DROPPED is one of several that a list says of one object, and is not in it."""
    held = _in_field(part, body)
    if DROPPED in part.over:
        return _is_there(part, body) and not any(
            assembly._is(v, part.writes) for v in held
        )
    return any(assembly._is(v, form) for v in held for form in part.over)


def _is_wrong(line: WriteOver, body: dict) -> bool:
    """Whether ``body`` holds a wrong form in every field ``line`` names."""
    return all(_holds_wrong(part, body) for part in line.parts)


def _allowed(part: Field, *, else_filled: bool) -> bool:
    """Whether what ``part`` writes over is what phase writes for want of a better. An
    empty field of one value is no part left out, but where phase fills it behind the
    line's words on every other card that prints them (``else_filled``)."""
    if part.over == (DROPPED,):
        return part.field in assembly._SETS or else_filled
    own = {MOVED: HAS_MOVED, TAKEN: HAS_TAKEN}.get(part.writes, DEFAULTS)
    return part.over != () and {*part.over} <= own


def _is_right(line: WriteOver, body: dict) -> bool:
    """Whether ``body`` holds every form ``line`` writes, and nothing where it says the
    part has moved."""
    return all(
        _is_there(part, body) and not _in_field(part, body)
        if part.writes in (MOVED, TAKEN)
        else any(assembly._is(v, part.writes) for v in _in_field(part, body))
        for part in line.parts
    )


def _of_wrong_forms(line: WriteOver, typed: list[Typed]) -> list[Typed]:
    """THE CENSUS: every sentence that prints a word of ``line`` and holds its wrong
    forms in one body, read by our grammar or not."""
    return [
        said
        for said in typed
        if said.printed_for(line) and any(_is_wrong(line, body) for body in said.bodies)
    ]


def _witnesses(line: WriteOver, typed: list[Typed]) -> list[Typed]:
    """The sentences that show the form: phase's own reading and ours are the same, a
    word of the line is printed, and one body holds all that the line writes."""
    changed = _alone(line, typed)
    return [
        said
        for said in typed
        if said.differ == []
        and said.card not in changed
        and said.printed_for(line)
        and any(_is_right(line, body) for body in said.bodies)
    ]


def _one_for_the_other(said: Typed, line: WriteOver) -> list[tuple[Field, str, object]]:
    """The wrong values of a sentence ``line`` writes: the part, the field, the value."""
    differ = said.differ or []
    return [
        (part, diff.field, diff.typed)
        for diff in differ
        for part in line.parts
        if assembly._may_write(part, diff, differ)
    ]


def _spoiled(
    witness: Typed, line: WriteOver, wrong: list[tuple[Field, str, object]]
) -> tuple[dict, dict]:
    """The raw record of ``witness`` with the ``wrong`` values of a changed card, field
    for field, in place of what the line writes; and the record as phase has it."""
    for rec in test_phase_records(witness.card):
        out = copy.deepcopy(rec)
        for body in _bodies_of(witness.words, out):
            if not _is_right(line, body):
                continue
            for part, name, value in wrong:
                for names, node in list(_own_nodes(body)):
                    if part.node not in names:
                        continue
                    if DROPPED in part.over and name in assembly._SETS:
                        held = node.get(name) or []
                        node[name] = [
                            v for v in held if not assembly._is(v, part.writes)
                        ]
                    elif part.writes in (MOVED, TAKEN) or any(
                        assembly._is(v, part.writes)
                        for held in [node.get(name)]
                        for v in (held if isinstance(held, list) else [held])
                    ):
                        node[name] = copy.deepcopy(value)
        if out != rec:
            return out, rec
    raise AssertionError(f"nothing of {witness.card} was spoiled")


def _bodies_of(words: str, rec: dict) -> list[dict]:
    of_lines = [
        node
        for line in oracle_dispatch.lines(rec)
        if line.words == words
        for node in _listed_nodes(line)
    ]
    return of_lines + [
        body
        for place in places(rec)
        for span, _front, bodies in assembly._sentences(place)
        if place.words[slice(*span)] == words
        for body in _with_its_trigger(place, bodies)
    ]


def _comes_back(changed: Typed, witness: Typed, line: WriteOver) -> bool:
    """THE ROUND TRIP: whether ``line`` alone gives phase's own record of ``witness``
    back where the wrong values of ``changed`` were put into it, and writes nothing
    where one part of them was left right."""
    wrong = _one_for_the_other(changed, line)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(assembly, "WRITES_OVER", (line,))
        spoiled, was = _spoiled(witness, line, wrong)
        if not write_over_phase(spoiled) or not assembly._same(spoiled, was):
            return False
        for right in line.parts if line.beside else ():
            half, _was = _spoiled(witness, line, [w for w in wrong if w[0] != right])
            if write_over_phase(half):
                return False
    return True


def _breaks(line: WriteOver, typed: list[Typed], cards: OfFew) -> list[str]:
    """The laws of a line under three cards that ``line`` does not keep."""
    changed = [s for s in typed if s.written_by(line) and s.printed_for(line)]
    census = _of_wrong_forms(line, typed)
    witnesses = _witnesses(line, typed)
    forms = [
        value for said in changed for *_at, value in _one_for_the_other(said, line)
    ]
    left = {said.card for said in census if said not in changed}
    laws = {
        "it writes over what phase writes for want of a better": all(
            _allowed(part, else_filled=witnesses != [] and not left)
            for part in line.parts
        )
        and all(form["value"] == 1 for form in forms if assembly._is(form, "Fixed")),
        "its words do not decide which cards it changes": _alone(line, typed)
        == _alone(line, typed, by_words=False),
        "each card it changes is named": {said.card for said in changed}
        == cards.changed,
        "each card with the wrong forms it leaves is named": left
        == cards.right | cards.misread,
        "two other cards show the form": len({said.card for said in witnesses})
        >= WITNESSES,
        "a witness spoiled comes back": all(
            _comes_back(one, witness, line) for one in changed for witness in witnesses
        ),
    }
    return [law for law, holds in laws.items() if not holds]


#: THE LINES UNDER THREE CARDS, by their first word.
OF_FEW: dict[object, OfFew] = {
    # ``test_oracle_top_unread_2.py``: the Wizard's own "Counter target noncreature
    # spell unless its controller pays {1}"
    ("with", assembly.ANYTHING): OfFew(changed=frozenset({"Mage's Attendant"})),
    "opponent": OfFew(
        changed=frozenset({"Disorienting Choice", "Mega Flare", "Shellshock"}),
        # "tap up to one untapped creature you control", once for each opponent
        right=frozenset({"Nihiloor"}),
        # "they control with a rejection counter on it": no arm reads it yet
        misread=frozenset({"Tolarian Contempt"}),
    ),
    ("that", "player", "controls"): OfFew(
        changed=frozenset({"Ember Gale"}),
        # "you control" stands beside "that player controls" on these
        right=frozenset(
            {
                "Archaeomancer's Map",
                "Arm with Aether",
                "Commando Raid",
                "Crackling Doom",
                "Flames of the Raze-Boar",
                "Hapatra, the Desert Fang",
                "Intellectual Offering",
                "Jurin, Leading the Charge",
                "Nature's Will",
                "Popular Entertainer",
                "Professor Onyx",
            }
        ),
        # a named player's, an opponent's or each one's: of these the choices of "each
        # opponent" have a line of their own, and no arm reads the others whole
        misread=frozenset(
            {
                "Curse of the Pierced Heart",
                "Disorienting Choice",
                "Garland, Royal Kidnapper",
                "Jovial Evil",
                "Mana Web",
                "Mega Flare",
                "Nihiloor",
                "Oriss, Samite Guardian",
                "Shellshock",
                "The Black Gate",
                "Vial Smasher the Fierce",
                "Windgrace's Judgment",
            }
        ),
    ),
    ("put", "there"): OfFew(
        changed=frozenset({"Abyssal Harvester"}),
        # "that was discarded or put there from a library": no form for the first
        misread=frozenset({"Ghost of Ramirez DePietro"}),
    ),
    ("an", "opponents", "graveyard"): OfFew(
        changed=frozenset({"Soovril, Patient Antiquarian"}),
        # "your graveyard" is said by the controller, "a graveyard" is anybody's
        right=frozenset(
            {
                "Abyssal Harvester",
                "Brought Back",
                "Faith's Reward",
                "Garna, the Bloodflame",
                "Gerrard, Weatherlight Hero",
                "Ghost of Ramirez DePietro",
                "Grim Return",
                "Kagha, Shadow Archdruid",
                "Niambi, Beloved Protector",
                "Night Nurse, Healer of Heroes",
                "Reenact the Crime",
                "Salvager of Ruin",
                "Samwise the Stouthearted",
                "Spelltwine",  # the one of its two targets that is yours
                "The Fourteenth Doctor",
                "Thrilling Encore",
            }
        ),
        # "card other than a basic land card from an opponent's graveyard": a card of no
        # zone to phase, and no arm reads it
        misread=frozenset({"Kotose, the Silent Spider"}),
    ),
    # phase says whose damage behind these words on every other card that prints them
    ("source", "you", "control"): OfFew(
        changed=frozenset({"Obosh, the Preypiercer"}),
        right=frozenset(),
        misread=frozenset(),
    ),
    "endures": OfFew(
        changed=frozenset({"Anafenza, Unyielding Lineage"}),
        # "it endures X": the creature that entered, or was turned face up
        right=frozenset({"Hamza, Might of the Yathan", "Warden of the Grove"}),
        misread=frozenset(),
    ),
}

CLOSED = "it writes over what phase writes for want of a better"
DECIDES = "its words do not decide which cards it changes"
NAMED = "each card with the wrong forms it leaves is named"
TRIP = "a witness spoiled comes back"


# invariant: a line that writes over a right form is told
@pytest.mark.parametrize(
    ("name", "line", "broken"),
    [
        # "that creature gains haste": phase says the creature of the event by the
        # effect's target, and by "affected" that it is that one
        (
            "Ogre Battledriver",
            WriteOver(
                ("haste",),
                "static_abilities",
                "affected",
                "TriggeringSource",
                ("ParentTarget",),
                (Field("GenericEffect", "target", MOVED, ("TriggeringSource",)),),
            ),
            [CLOSED],
        ),
        # "return it to its owner's hand": the same word "it" on many cards, and one of
        # them says "scry" beside it
        (
            "Alrund, God of the Cosmos",
            WriteOver(("scry",), "effect", "target", "SelfRef", ("ParentTarget",)),
            [CLOSED, DECIDES],
        ),
        # an empty target beside "affected" is no part that was dropped
        (
            "Earthbender Ascension",
            WriteOver(
                ("trample",), "GenericEffect", "target", "ParentTarget", (DROPPED,)
            ),
            [CLOSED, DECIDES],
        ),
        # three parts that say nothing together
        (
            "Variable Solutions",
            WriteOver(
                ("opponent",),
                "Typed",
                "controller",
                "You",
                (DROPPED,),
                (
                    Field(BODY, "player_scope", "Opponent", (DROPPED,)),
                    Field(BODY, "condition", "QuantityCheck", (DROPPED,)),
                ),
            ),
            [CLOSED, TRIP],
        ),
    ],
)
def test_a_line_that_writes_over_what_is_right_breaks_a_law(name, line, broken, typed):
    """Each changes one card, has witnesses and leaves nothing unread: what phase has is
    right, or the line is one card's. Two witnesses alone would let all of them in."""
    assert test_phase_records(name)
    (card,) = changed = _alone(line, typed)
    assert card.startswith(name)
    assert len({said.card for said in _witnesses(line, typed)}) >= WITNESSES
    left = {s.card for s in _of_wrong_forms(line, typed) if not s.written_by(line)}
    cards = OfFew(frozenset(changed), frozenset(left))
    assert _breaks(line, typed, cards) == broken


# invariant: phase's own record of the two that show the form of a bundle
@pytest.mark.parametrize("name", ["Arterial Flow", "Golbez, Crystal Collector"])
def test_the_witnesses_of_a_bundle_print_nothing_alike(name):
    assert test_phase_records(name)


# invariant: a slip of our grammar shows in the census
@pytest.mark.parametrize(
    ("name", "line"),
    [
        (
            "Amulet of Vigor",
            WriteOver(
                ("untap",), "SetTapState", "target", "SelfRef", ("TriggeringSource",)
            ),
        ),
        (
            "No Mercy",
            WriteOver(
                ("destroy",), "Destroy", "target", "SelfRef", ("TriggeringSource",)
            ),
        ),
    ],
)
def test_a_slip_of_our_own_grammar_turns_the_census_red(name, line, typed, monkeypatch):
    """ "It" read as the card itself wherever nothing is told: such a line finds its
    witnesses and stands on the closed list. The other cards of its words and of the
    form it calls wrong are the ones that tell."""
    told = ParseContext.it
    monkeypatch.setattr(ParseContext, "it", lambda self: told(self) or Named(SELF))
    census = {said.card for said in _of_wrong_forms(line, typed)}
    assert name in census
    slipped = [
        said
        for card in sorted(census)
        for rec in test_phase_records(card)
        for said in _typed(card, rec)
    ]
    assert name in _alone(line, slipped)
    assert name not in _alone(line, typed)
    broken = _breaks(line, slipped, OfFew(frozenset({name})))
    assert CLOSED not in broken
    assert {NAMED, "each card it changes is named"} & {*broken}


# invariant: what a line under three cards may write over
@pytest.mark.parametrize(
    ("line", "holds"),
    [
        (OF_EACH_ONE, True),
        (replace(OF_EACH_ONE, over=("You", "ParentTarget")), False),
        (replace(OF_EACH_ONE, over=()), False),
        (replace(OF_EACH_ONE, over=(DROPPED,)), False),
        (replace(OF_EACH_ONE, over=("Ref",)), False),
        (replace(OF_EACH_ONE, beside=(replace(NO_REPEAT, over=("You",)),)), False),
    ],
)
def test_what_a_line_under_three_may_write_over(line, holds):
    """By the closed list alone: an amount is a wrong form only where it has moved."""
    assert (CLOSED not in _breaks(line, [], OfFew(frozenset()))) == holds


# ── What the lines under three cards write ───────────────────────────────────

ONE_OF_EACH_OPPONENT = {"min": 0, "max": REPEATED}


@pytest.mark.parametrize(
    ("name", "at", "kinds"),
    [
        ("Disorienting Choice", 0, ["Artifact", "Enchantment"]),
        ("Mega Flare", 1, ["Creature"]),
        ("Shellshock", 0, ["Creature"]),
    ],
)
def test_one_target_of_each_opponent_is_chosen(name, at, kinds):
    """Each says "for each opponent, choose up to one target <kind> that player
    controls": phase has one of yours, chosen anew for each of them. The form written is
    the one it gives Dismantling Wave and Kitesail Larcenist."""
    ((_held, before, after),) = _changed(name)
    old, new = _bodies(before)[at], _bodies(after)[at]
    assert new["effect"]["type"] == "TargetOnly"
    arms = new["effect"]["target"].get("filters") or [new["effect"]["target"]]
    assert [arm["type_filters"] for arm in arms] == [[kind] for kind in kinds]
    assert {arm["controller"] for arm in arms} == {"TargetPlayer"}
    assert old["repeat_for"] == new["multi_target"]["max"]
    assert new["multi_target"] == ONE_OF_EACH_OPPONENT
    # nothing else of the ability is touched
    for arm in arms:
        arm["controller"] = "You"
    moved = {name: old[name] for name in ("repeat_for", "repeat_timing")}
    new.update(moved, multi_target=old["multi_target"])
    assert before == after


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("up to one target creature", "up to two target creatures"),
        ("up to one target creature", "a creature"),
        ("that player controls", "you control"),
        ("that player controls", "an opponent controls"),
        ("each opponent", "each other player"),
        ("each opponent", "each player"),
        ("choose up to one", "you may choose up to one"),
        ("that player controls", "that player controls and one they own"),
    ],
)
# invariant: a sentence one word away keeps phase's own form
def test_a_near_choice_for_each_opponent_is_left(was, now):
    (rec,) = test_phase_records("Shellshock")
    text = json.dumps(rec, ensure_ascii=False)
    assert was in text
    near = json.loads(text.replace(was, now))
    assert read_own_words(near) == near


def test_that_player_is_the_one_whose_creatures_were_spoken_of():
    """Ember Gale: "Creatures target player controls can't block this turn. ~ deals 1
    damage to each white and/or blue creature that player controls": phase has the first
    sentence's creatures as the target player's, the second's as yours."""
    ((_held, before, after),) = _changed("Ember Gale")
    (old, new) = (_bodies(rec)[1]["effect"] for rec in (before, after))
    assert [arm["controller"] for arm in old["target"]["filters"]] == ["You"] * 2
    for arm, color in zip(new["target"]["filters"], ("White", "Blue"), strict=True):
        assert arm["controller"] == "TargetPlayer"
        assert arm["properties"] == [{"type": "HasColor", "color": color}]
        arm["controller"] = "You"
    assert before == after


@pytest.mark.parametrize(
    ("was", "now"),
    [
        # another player's than the one spoken of, or nobody was
        ("creature that player controls", "creature you control"),
        ("creature that player controls", "creature an opponent controls"),
        ("creature that player controls", "creature their controller controls"),
        # which of two it is
        (
            "Creatures target player controls",
            "Target player chooses a player. Creatures",
        ),
        ("white and/or blue creature that", "white and/or blue thing that"),
    ],
)
# invariant: a sentence one word away keeps phase's own form
def test_a_near_sentence_of_that_player_is_left(was, now):
    (rec,) = test_phase_records("Ember Gale")
    text = json.dumps(rec, ensure_ascii=False)
    assert was in text
    near = json.loads(text.replace(was, now))
    assert read_own_words(near) == near


@pytest.mark.parametrize("whose", ["You", "Opponent", None])
# invariant: "that player" is nobody where the sentence before targets none
def test_that_player_is_nobody_where_no_player_was_targeted(whose):
    (rec,) = test_phase_records("Ember Gale")
    text = json.dumps(rec, ensure_ascii=False)
    said = '"controller": "TargetPlayer"'
    assert said in text
    near = json.loads(text.replace(said, f'"controller": {json.dumps(whose)}'))
    assert read_own_words(near) == near


def test_the_card_endures_and_not_the_creature_that_died():
    """Anafenza, Unyielding Lineage: "Whenever another nontoken creature you control
    dies, ~ endures 2" (CR 701.63a)."""
    ((_held, before, after),) = _changed("Anafenza, Unyielding Lineage")
    (was,), (now,) = _bodies(before), _bodies(after)
    assert was["effect"].pop("subject") == {"type": "TriggeringSource"}
    assert now["effect"].pop("subject") == {"type": "SelfRef"}
    assert before == after


# invariant: who endures is read as phase has it
@pytest.mark.parametrize(
    "name",
    [
        # "~ endures X", "~ endures 1": the card itself
        "Krumar Initiate",
        "Sinkhole Surveyor",
        # "whenever a creature you control is turned face up, it endures X"
        "Hamza, Might of the Yathan",
    ],
)
def test_who_endures_is_read_as_phase_has_it(name, typed):
    line = next(line for line in assembly.WRITES_OVER if line.words == ("endures",))
    (said,) = [s for s in typed if s.card == name and s.printed_for(line)]
    assert said.differ == []


@pytest.mark.parametrize(
    "now", ["it endures 2", "that creature endures 2", "~ endures 2 or 3", "~ endures"]
)
# invariant: a sentence one word away keeps phase's own form
def test_a_near_sentence_of_who_endures_is_left(now):
    (rec,) = test_phase_records("Anafenza, Unyielding Lineage")
    text = json.dumps(rec, ensure_ascii=False)
    assert "~ endures 2" in text
    near = json.loads(text.replace("~ endures 2", now))
    assert read_own_words(near) == near


# ── The cards the lines leave alone ──────────────────────────────────────────


# invariant: phase is right, or our grammar does not read the sentence whole
@pytest.mark.parametrize(
    "name",
    [
        # one body for the choice and what is done to it: there is no filter to write
        "Decoy Gambit",
        # "they control with a rejection counter on it" is read by no arm
        "Tolarian Contempt",
        # the head "for any number of opponents" is parked
        "Windgrace's Judgment",
        # which of two targets was chosen: phase has no such word behind a "destroy"
        "Mogg Assassin",
        # a body is missing
        "Dark Salvation",
        "Surge of Zeal",
        "Wojek Siren",
        # "you control" beside a repeat for each opponent is what the words say, and
        # ``ScopedPlayer`` is phase's word where each of them does it
        "Nihiloor",
        "Tempt with Glory",
        "Turf War",
        # "it endures X" is the creature that entered or was turned up
        "Warden of the Grove",
        "Hamza, Might of the Yathan",
        # phase is right
        "Ogre Battledriver",
        "Earthbender Ascension",
        "Alrund, God of the Cosmos",
        # the field holds what another sentence of the card says
        "Smother",
        "Bandit's Talent",
        "Lamplight Phoenix",
        "Shantotto, Tactician Magician",
        # and the others that a door of two witnesses alone made worse
        "Selfcraft Mechan",
        "Gargantuan Gorilla",
        "Oxidize",
        "Ayara, Furnace Queen",
        "Bond of Revival",
        "Spawning Bed",
        "Incubator Drone",
        "Excavation",
        "Flailing Soldier",
        "Quintorius, History Chaser",
        "Bitter Chill",
        "Damnation",
        "Perish",
        "Soul Echo",
        "HYDRA Troopers",
        "Forbidden Ritual",
        "Grist, the Hunger Tide",
        "Flame Spill",
        "Heated Argument",
        "Recommission",
        "Ordeal of Purphoros",
        "Ace, Fearless Rebel",
        "Aether Storm",
        "Ludevic, Necrogenius",
        "Printlifter Ooze",
        "Stone Haven Outfitter",
        "The Destined Thief",
        "The Last Ronin's Technique",
        "Throne of Eldraine",
        "Undercity Upheaval",
        "Flames of the Blood Hand",
        "Barrensteppe Siege",
        "Hunter's Talent",
        "Intermediate Chirography",
        "The Destruction of Praxis",
        "Charred Graverobber",
    ],
)
def test_a_card_no_line_writes(name):
    assert _changed(name) == []


# ── The canaries ─────────────────────────────────────────────────────────────


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    "name", ["Lethal Throwdown", "Thallid Omnivore", "Boneyard Desecrator"]
)
def test_what_the_cost_sacrificed_canary(name):
    assert _changed(name), (
        f"phase types {name}'s condition on the sacrificed object itself: close the "
        "note to phase, and take the line of `assembly.WRITES_OVER` out where no "
        "card needs it"
    )


@pytest.mark.retirement_canary
def test_the_card_endures_canary():
    assert _changed("Anafenza, Unyielding Lineage"), (
        "phase has Anafenza herself endure: close the note to phase and take the line of "
        "`assembly.WRITES_OVER` out"
    )


@pytest.mark.retirement_canary
def test_that_players_creatures_canary():
    assert _changed("Ember Gale"), (
        "phase writes Ember Gale's damage to that player's creatures itself: close the "
        "note to phase and take the line of `assembly.WRITES_OVER` out"
    )


@pytest.mark.retirement_canary
@pytest.mark.parametrize("name", ["Disorienting Choice", "Mega Flare", "Shellshock"])
def test_one_target_of_each_opponent_canary(name):
    assert _changed(name), (
        f"phase types {name}'s choice as one target of each opponent itself: close the "
        "note to phase, and take the line of `assembly.WRITES_OVER` out where no card "
        "needs it"
    )


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    "name", ["Ramses Overdark", "Venomous Vines", "Cut the Earthly Bond"]
)
def test_any_enchanted_canary(name):
    assert _changed(name), (
        f"phase types {name}'s creatures by HasAttachment itself: close the note to "
        "phase, and take the lines of `assembly.WRITES_OVER` out where no card needs "
        "them"
    )
