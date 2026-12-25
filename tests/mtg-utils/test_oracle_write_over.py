"""Where phase typed a sentence itself and one field of it is missing or wrong: a rule
that names the field writes it, and nothing else (``_card_ir/oracle/assembly.py``,
``WRITES_OVER``; the parser guide's rule 9)."""

import ast
import copy
import json
import re
from pathlib import Path

import pytest

from mtg_utils._card_ir.oracle import assembly, read_own_words, write_over_phase
from mtg_utils._card_ir.oracle.assembly import BODY, DROPPED, TRIGGER, WriteOver
from mtg_utils._card_ir.oracle.context import FIRST_GROUP
from mtg_utils._card_ir.oracle.walk import links, places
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
        for held in ("abilities", "triggers"):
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
#: The least cards of the pool a pattern is seen in.
CARDS_OF_A_PATTERN = 3
#: How a line's comment gives them, counted by ``oracle_run.py`` with the line alone.
COUNTED = re.compile(r"\b(\d+) cards of the pool \(\d{4}-\d\d-\d\d\)")


def _faults(line: WriteOver, comment: str) -> list[str]:
    """What is wrong with ``line`` and the comment above it."""
    names = (line.node, line.field, line.writes, *line.over)
    said = COUNTED.search(comment)
    faults = {
        "a whole instruction is no one field": line.field in WHOLE,
        "a word is one word in small letters": not line.words
        or any(re.fullmatch(r"[a-z]+", word) is None for word in line.words),
        "a form's name is one word": any(len(name.split()) != 1 for name in names),
        "no count of the pool's cards with its day": said is None,
        "a pattern is seen in three cards": said is not None
        and int(said[1]) < CARDS_OF_A_PATTERN,
    }
    return [fault for fault, holds in faults.items() if holds]


def _writes_over(line: WriteOver) -> list[str]:
    """The cards of the snapshot ``line`` changes where it stands alone."""
    changed = []
    for card in snapshot_records():
        for rec in test_phase_records(card["name"]):
            if assembly.of_words((line,), str(rec.get("oracle_text") or "")):
                changed += [card["name"]] * write_over_phase(copy.deepcopy(rec))
    return changed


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


@pytest.mark.parametrize(
    ("line", "comment"), _table(), ids=lambda held: getattr(held, "words", [""])[0]
)
def test_a_line_of_the_table_is_a_pattern(line, comment, declared):
    assert _faults(line, comment) == []
    declared(line)
    assert _writes_over(line)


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
            )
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
    "line",
    [
        WriteOver(("zeppelin",), BODY, "duration", "UntilEndOfTurn"),
        _line(words=("saproling",), over=("QuantityCheck",)),
        _line(writes="type", over=("QuantityCheck", "And", "Not")),
    ],
    ids=["a word nobody prints", "a wrong form nobody has", "a name of no form"],
)
def test_a_line_no_card_needs_is_told(line, declared):
    """It is no line of the table's: standing alone it changes no card."""
    declared(line)
    assert _faults(line, SEEN) == []
    assert not _writes_over(line)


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
@pytest.mark.parametrize(
    "name", ["Ramses Overdark", "Venomous Vines", "Cut the Earthly Bond"]
)
def test_any_enchanted_canary(name):
    assert _changed(name), (
        f"phase types {name}'s creatures by HasAttachment itself: close the note to "
        "phase, and take the lines of `assembly.WRITES_OVER` out where no card needs "
        "them"
    )
