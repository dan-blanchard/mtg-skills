"""A printed line that is a static ability or a replacement: read whole, laid beside the
nodes phase wrote for that very line (``_card_ir/oracle/oracle_dispatch.py``, with the
arms of ``oracle_static.py`` and ``oracle_replacement.py``)."""

import copy

import pytest

from mtg_utils._card_ir.oracle import (
    assembly,
    beside_phase,
    doc,
    oracle_dispatch,
    oracle_trigger,
    read_own_words,
    walk,
    write_over_phase,
)
from mtg_utils._card_ir.shape_compat import restore_renamed_shapes
from mtg_utils.testkit import test_phase_records

pytestmark = pytest.mark.usefixtures("no_trees")

SELF = {"type": "SelfRef"}
TRIGGERING = {"type": "TriggeringSource"}


def _typed(types: list, controller: str | None = None, *properties: dict) -> dict:
    return {
        "type": "Typed",
        "type_filters": types,
        "controller": controller,
        "properties": [*properties],
    }


ENCHANTED = _typed(["Creature"], None, {"type": "EnchantedBy"})
EVEN = {"type": "ManaValueParity", "parity": {"type": "Fixed", "value": "Even"}}
ODD = {"type": "ManaValueParity", "parity": {"type": "Fixed", "value": "Odd"}}


def _line(rec: dict, words: str) -> oracle_dispatch.Line:
    (found,) = (line for line in oracle_dispatch.lines(rec) if words in line.words)
    return found


# ── What a line reads ────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "words"),
    [
        ("Pacifism", "Enchanted creature can't attack or block."),
        ("Arrest", "and its activated abilities can't be activated"),
        ("Faith's Fetters", "unless they're mana abilities"),
        ("Kulrath Knight", "with counters on them can't attack or block"),
        ("Hobble", "Enchanted creature can't attack."),
        ("Furnace of Rath", "a permanent or player"),
        ("Gisela, Blade of Goldnight", "double that damage"),
        ("City on Fire", "triple that damage"),
        ("Torbran, Thane of Red Fell", "a red source you control"),
        ("Fiendish Duo", "an opponent"),
    ],
)
def test_a_line_is_read_as_phase_has_it(name, words):
    (rec,) = test_phase_records(name)
    line = _line(rec, words)
    read = oracle_dispatch.read_line(line.words)
    assert read is not None
    assert [where for where, _node in read] == [where for where, _node in line.nodes]
    assert oracle_dispatch.compared(line, read) == []


_CANT_ACT = (
    "Enchanted creature can't attack or block, and its activated abilities{} can't be "
    "activated."
)
_DOUBLES = (
    "If a source you control would deal damage to an opponent, it deals double that "
    "damage {} instead."
)
_MORE = (
    "If a source you control would deal damage to a player, it deals that much damage "
    "plus {} instead."
)
_BY_RED = (
    "If a red source would deal damage to a permanent or player{}, it deals double that "
    "damage instead."
)


@pytest.mark.parametrize(
    ("read", "left"),
    [
        (
            "Enchanted creature can't block if it's black.",
            "Enchanted creature can't block unless it's black.",
        ),
        (
            "Enchanted creature can't attack or block.",
            "Enchanted creature can't attack or block alone.",
        ),
        (
            "Creatures you control can't block.",
            "Creatures you control can't block Walls.",
        ),
        (
            "Your opponents can't block with creatures with even mana values.",
            "Your opponents can't block with creatures they control.",
        ),
        (
            "Your opponents can't block with creatures with even mana values.",
            "Your opponents can't block with creatures with prime mana values.",
        ),
        (
            "Enchanted creature can't block.",
            'Enchanted creature has "This creature can\'t block."',
        ),
        (
            _CANT_ACT.format(""),
            _CANT_ACT.format(" with {T} in their costs"),
        ),
        (
            _DOUBLES.format("to that player"),
            _DOUBLES.format("to you"),
        ),
        (
            _MORE.format(1),
            _MORE.format("X"),
        ),
        (
            _BY_RED.format(""),
            _BY_RED.format(" this turn"),
        ),
    ],
)
def test_a_line_with_a_word_left_is_refused(read, left):
    assert oracle_dispatch.read_line(read) is not None
    assert oracle_dispatch.read_line(left) is None


# ── Which printed line a node is of ──────────────────────────────────────────


@pytest.mark.parametrize(
    ("words", "line", "says"),
    [
        ("~ can't block.", "This creature can't block.", True),
        ("~ can't block.", "Varchild can't block.", True),
        ("~ can't block.", "Varchild, Betrayer of Kjeldor can't block.", True),
        ("~ can't block.", "That creature can't block.", False),
        ("~ has flying.", "Varchild has flying. (It's blocked by reach.)", True),
        ("~ has flying.", "Varchild has flying as long as it's your turn.", False),
        ("Elves you control have reach.", "Other Elves you control have reach.", False),
        ("Goblins can't block.", "This creature and Goblins can't block.", False),
    ],
)
def test_the_whole_printed_line(words, line, says):
    assert doc.says_the_line(words, line) == says


def test_a_node_of_a_part_of_the_line_is_of_no_line():
    """Platinum Angel's second half phase has, and not the first: it is not laid beside
    a line it says a part of."""
    for rec in test_phase_records("Platinum Angel"):
        assert rec["static_abilities"]
        assert [line.words for line in oracle_dispatch.lines(rec)] == []


# ── What a rule writes there ─────────────────────────────────────────────────


def _written(name: str) -> tuple[dict, dict]:
    (rec,) = test_phase_records(name)
    return rec, read_own_words(rec)


@pytest.mark.parametrize("name", ["Hobble", "Kirtar's Desire"])
def test_a_static_of_others_on_two_cards_is_left(name):
    """ "Enchanted creature can't block if it's black", which phase has of the card
    itself: two cards are no pattern for a line of ``assembly.WRITES_OVER`` (the third,
    Void Winnower, is phase's own since v0.155.0), and the line is told."""
    was, now = _written(name)
    assert was["static_abilities"] == now["static_abilities"]
    (line,) = (held for held in was["static_abilities"] if held["mode"] == "CantBlock")
    assert line["affected"] == SELF
    assert [read.words for read in beside_phase(was) if read.differ] == [
        line["description"]
    ]


# invariant: phase says it since v0.155.0, and the base has that pin
def test_phase_says_which_creatures_cannot_block():
    """Void Winnower: "Your opponents can't block with creatures with even mana
    values", the card's own line in phase's reading before v0.155.0."""
    was, now = _written("Void Winnower")
    (line,) = [held for held in was["static_abilities"] if held["mode"] == "CantBlock"]
    assert line["affected"] == _typed(["Creature"], "Opponent", EVEN)
    assert line in now["static_abilities"]


def test_whose_damage_is_doubled():
    was, now = _written("Obosh, the Preypiercer")
    ((before,), (after,)) = was["replacements"], now["replacements"]
    assert "damage_source_filter" not in before
    assert after == {**before, "damage_source_filter": _typed([], "You", ODD)}


def _of_obosh(**held) -> dict:
    (rec,) = copy.deepcopy(test_phase_records("Obosh, the Preypiercer"))
    rec["replacements"][0].update(held)
    return rec


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.parametrize(
    "held",
    [
        {"event": "DealtDamage"},
        {"damage_modification": {"type": "Triple"}},
        {"combat_scope": "CombatOnly"},
    ],
    ids=lambda held: next(iter(held)),
)
def test_a_second_field_of_a_line_stops_the_write(held):
    """Obosh with one field more spoiled: nothing is written, and the line is told."""
    rec = _of_obosh(**held)
    was = copy.deepcopy(rec)
    assert not write_over_phase(rec)
    assert rec == was
    assert [read.words for read in beside_phase(rec) if read.in_more] == [
        rec["oracle_text"].split("\n")[-1]
    ]
    assert write_over_phase(_of_obosh())


# invariant: held before, asked of another card now
def test_a_line_of_another_group_than_was_read_is_left():
    rec = _of_obosh(damage_source_filter=_typed(["Creature"], "You"))
    assert not write_over_phase(rec)


# invariant: asked as phase v0.155.0 says it, and the base has that pin
def test_a_line_of_more_nodes_than_were_read_is_left():
    rec = _of_obosh()
    rec["replacements"].append(copy.deepcopy(rec["replacements"][0]))
    assert not write_over_phase(rec)


# invariant: asked as phase v0.155.0 says it, and the base has that pin
def test_a_line_printed_twice_is_left():
    """Which node is of which line is not told then."""
    rec = _of_obosh()
    rec["oracle_text"] += "\n" + rec["oracle_text"].split("\n")[-1]
    assert not write_over_phase(rec)


# invariant: asked as phase v0.155.0 says it, and the base has that pin
def test_a_line_that_is_not_printed_is_left():
    rec = _of_obosh()
    rec["oracle_text"] += " This is no line of Obosh's."
    assert not write_over_phase(rec)


# invariant: asked as phase v0.155.0 says it, and the base has that pin
def test_two_nodes_of_one_line_are_both_compared():
    """Stasis Cocoon's two nodes hold the card itself in three places, one of them in
    the mode's own filter: no line of the table names both fields."""
    for rec in test_phase_records("Stasis Cocoon"):
        (read,) = (read for read in beside_phase(rec) if read.differ)
        assert sorted(diff.field for diff in read.differ) == [
            "affected",
            "affected",
            "source_filter",
        ]
        assert not write_over_phase(copy.deepcopy(rec))


def test_a_replacements_empty_field_goes_as_phase_has_it():
    """A replacement has no field for what it does not say: nothing written there is no
    field that says nothing."""
    (rec,) = copy.deepcopy(test_phase_records("Furnace of Rath"))
    (node,) = rec["replacements"]
    held = {**node, "combat_scope": "CombatOnly"}
    line = oracle_dispatch.Line(0, node["description"], [("replacements", held)])
    read = oracle_dispatch.read_line(line.words)
    assert read is not None
    (diff,) = oracle_dispatch.compared(line, read)
    assembly._put(diff)
    assert held == node


# ── A line phase parked whole ────────────────────────────────────────────────


DOUBLES = (
    "If a source would deal damage to a permanent or player, it deals double that "
    "damage to that permanent or player instead."
)


def _parked(name: str, words: str) -> tuple[dict, dict]:
    """``name`` as it stood if phase had parked its line ``words``, and the parked
    ability: phase's own form of one, Dauntless Bodyguard's."""
    (rec,) = copy.deepcopy(test_phase_records(name))
    (other,) = copy.deepcopy(test_phase_records("Dauntless Bodyguard"))
    body = other["abilities"][0]
    assert body["effect"]["type"] == "Unimplemented"
    assert body["effect"]["description"] == body["description"]
    body["description"] = body["effect"]["description"] = words
    for held in oracle_dispatch.LISTS:
        rec[held] = [node for node in rec[held] if node["description"] != words]
    rec["abilities"].append(body)
    return rec, body


# invariant: the way in for a parked line stood before; these lines show it now that no
# arm reads one the pool parks
@pytest.mark.parametrize(
    ("name", "words"),
    [
        ("Furnace of Rath", DOUBLES),
        ("Hobble", "Enchanted creature can't attack."),  # in front of "can't block"
    ],
)
def test_a_parked_line_becomes_phases_own_node(name, words):
    """Two lines phase reads, parked by hand: what is put in their place is what phase
    has there. No card of the pool parks a line an arm reads (2026-12-26)."""
    rec, _body = _parked(name, words)
    assert [rec] != test_phase_records(name)
    assert oracle_dispatch.type_parked_lines(rec)
    assert [rec] == test_phase_records(name)


# invariant: a line with a word nobody reads stays parked
@pytest.mark.parametrize(
    "name",
    [
        # an object chosen as it enters and kept: phase holds these three back itself
        "Dauntless Bodyguard",
        "Tyrannical Pitlord",
        "Scheming Fence",
        "Council of the Absolute",  # a card name
        "Predatory Sludge",  # a second sentence behind it
        "Grifter's Blade",  # "it could be attached to"
        "Sower of Discord",  # two players
        "Callous Oppressor",  # an opponent chooses
        "Razor Boomerang",  # damage dealt by what grants the quoted ability
        "Tomik, Distinguished Advokist",  # what they can't is to play a card
        "Hyperion, Supreme Hero",  # damage prevented, but for so much
    ],
)
def test_a_parked_line_with_a_word_left_stays_parked(name):
    for rec in test_phase_records(name):
        copied = copy.deepcopy(rec)
        assert not oracle_dispatch.type_parked_lines(copied)
        assert copied == rec


def _more(body: dict) -> None:
    body["sub_ability"] = {**body, "sub_ability": None}


def _paid(body: dict) -> None:
    body["cost"] = {"type": "Tap"}


def _in_part(body: dict) -> None:
    body["effect"]["description"] = "it deals double that damage"


def _activated(body: dict) -> None:
    body["kind"] = "Activated"


# invariant: the same refusals as before, on a line an arm reads
@pytest.mark.parametrize("spoil", [_more, _paid, _in_part, _activated])
def test_what_stands_beside_the_parked_line_keeps_it_parked(spoil):
    """An instruction behind it, a cost, a part of the line phase read: then the parked
    ability is not the line and nothing else."""
    rec, body = _parked("Furnace of Rath", DOUBLES)
    spoil(body)
    was = copy.deepcopy(rec)
    assert not oracle_dispatch.type_parked_lines(rec)
    assert rec == was


# invariant: the same refusal as before, on a line an arm reads
def test_a_parked_line_with_a_node_of_its_own_stays_parked():
    rec, _body = _parked("Furnace of Rath", DOUBLES)
    ((node,),) = (r["replacements"] for r in test_phase_records("Furnace of Rath"))
    rec["replacements"].append(node)
    assert not oracle_dispatch.type_parked_lines(rec)


# invariant: the same place as before, for a line an arm reads
def test_a_line_goes_where_it_is_printed():
    """Between the nodes of the line before and of the line behind."""
    rec, _body = _parked("Furnace of Rath", DOUBLES)
    printed = str(rec["oracle_text"])
    rec["oracle_text"] = f"This creature enters tapped.\n{printed}\nIt can't block."
    said = "~ enters tapped."
    rec["replacements"] = [{"description": said}, {"description": "It can't block."}]
    assert oracle_dispatch.type_parked_lines(rec)
    assert [held["description"] for held in rec["replacements"]] == [
        said,
        DOUBLES,
        "It can't block.",
    ]


# ── A trigger's head ─────────────────────────────────────────────────────────

HOST = {"type": "AttachedTo"}
FLIER = _typed(["Creature"], None, {"type": "WithKeyword", "value": "Flying"})
DIES = {"mode": "ChangesZone", "origin": "Battlefield", "destination": "Graveyard"}


@pytest.mark.parametrize(
    "name",
    [
        "Sengir Vampire",  # a creature dealt damage by ~ this turn dies
        "Soul Collector",
        "Abduction",  # enchanted creature dies
        "Adaptive Omnitool",  # equipped creature attacks
        "Aetherstorm Roc",  # ~ or another creature you control enters
        "Curiosity",  # deals damage to an opponent
        "Necroskitter",  # an opponent controls with a -1/-1 counter on it
    ],
)
def test_an_event_of_one_object_is_read_as_phase_has_it(name):
    rec = restore_renamed_shapes(test_phase_records(name)[0])
    read = [(oracle_trigger.event_of(t["description"]), t) for t in rec["triggers"]]
    said = [(event, trig) for event, trig in read if event is not None]
    assert said
    for event, trig in said:
        assert assembly.differences(event, trig, assembly.TRIGGER) == []


@pytest.mark.parametrize(
    ("words", "left"),
    [
        (
            "Whenever a creature with flying dies, draw a card.",
            "Whenever a creature with power equal to its toughness dies, draw a card.",
        ),
        (
            "Whenever a creature you control attacks, draw a card.",
            "Whenever a creature you own but don't control attacks, draw a card.",
        ),
        (
            "Whenever a creature dealt damage by ~ this turn dies, draw a card.",
            "Whenever a creature dealt damage by ~ this combat dies, draw a card.",
        ),
        (
            "Whenever ~ attacks, draw a card.",
            "Whenever ~ attacks during your turn, draw a card.",
        ),
    ],
)
def test_an_event_with_a_word_left_has_no_fields(words, left):
    assert oracle_trigger.event_of(words) is not None
    assert oracle_trigger.event_of(left) is None


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.parametrize(
    ("name", "fields"),
    [
        (
            "Trophy Hunter",
            {
                **DIES,
                "valid_card": FLIER,
                "condition": {"type": "DealtDamageBySourceThisTurn"},
            },
        ),
        ("Darksteel Garrison", {"mode": "Taps", "valid_card": HOST}),
    ],
)
def test_an_event_phase_left_as_words(name, fields):
    """Its own fields are written, and nothing else of the trigger moves."""
    was, now = _written(name)
    ((old, new),) = (
        pair
        for pair in zip(was["triggers"], now["triggers"], strict=True)
        if pair[0] != pair[1]
    )
    assert isinstance(old["mode"], dict)
    assert new == {**old, **fields}
    assert {k: v for k, v in now.items() if k != "triggers"} == {
        k: v for k, v in was.items() if k != "triggers"
    }


def test_phase_reads_who_dealt_the_damage():
    """Unscythe, Killer of Kings: "a creature dealt damage by equipped creature this
    turn dies", an event phase left as words before v0.155.0."""
    rec = restore_renamed_shapes(test_phase_records("Unscythe, Killer of Kings")[0])
    (trig,) = rec["triggers"]
    held = {"type": "DealtDamageThisTurnBySource", "source": HOST}
    assert {field: trig[field] for field in DIES} == DIES
    assert trig["valid_card"] == _typed(["Creature"])
    assert trig["condition"] == held


@pytest.mark.parametrize(
    "name",
    [
        "Vampiric Embrace",  # "that creature": the dead one, or the enchanted one?
        "Scythe of the Wretched",  # the sentence behind it is not read
        "Shadow Urchin",  # "that many" of an event that counts nothing
        "Master Symmetrist",  # power equal to its toughness
        "Jon Irenicus, Shattered One",  # you own but don't control
        "Kassandra, Eagle Bearer",  # a legendary Equipment attached to it
    ],
)
def test_an_event_that_is_not_read_whole_stays_words(name):
    for rec in test_phase_records(name):
        copied = copy.deepcopy(rec)
        assert not oracle_dispatch.type_the_events(copied)
        assert copied == rec


@pytest.mark.parametrize(
    ("source", "it", "creature", "card"),
    [
        ("~", TRIGGERING, TRIGGERING, TRIGGERING),
        ("equipped creature", None, None, TRIGGERING),
    ],
)
def test_an_event_of_two_objects_names_one_only_where_one_is_of_the_kind(
    source, it, creature, card
):
    """ "That creature" is the one that died or the one that dealt the damage; a card in
    a graveyard only the first is. The card itself is called by its name (CR 201.5)."""
    words = f"Whenever a creature dealt damage by {source} this turn dies, draw a card."
    event = oracle_trigger.event_of(words)
    assert event is not None
    told = oracle_trigger.named_by({**event, "description": words})
    named = (told.it(), told.that("creature"), told.that("card"))
    assert tuple(one and one.node for one in named) == (it, creature, card)


def _asked_beside(trig: dict) -> None:
    trig["condition"] = {"type": "MinCoAttackers", "minimum": 1}


def _another_body(trig: dict) -> None:
    trig["execute"]["effect"]["count"] = {"type": "Fixed", "value": 2}


def _paid_beside(trig: dict) -> None:
    trig["execute"]["optional"] = True


@pytest.mark.parametrize("spoil", [_asked_beside, _another_body, _paid_beside])
def test_a_trigger_wrong_in_more_than_its_event_is_left(spoil):
    (rec,) = copy.deepcopy(test_phase_records("Trophy Hunter"))
    (trig,) = (t for t in rec["triggers"] if isinstance(t["mode"], dict))
    spoil(trig)
    was = copy.deepcopy(rec)
    assert not oracle_dispatch.type_the_events(rec)
    assert rec == was


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.parametrize(
    ("name", "fields"),
    [
        ("Trophy Hunter", {"valid_card": SELF}),
        ("Trophy Hunter", {"valid_card": _typed(["Creature"])}),  # no "with flying"
        ("Trophy Hunter", {"origin": "Hand"}),
        ("Trophy Hunter", {"destination": "Exile"}),
        ("Darksteel Garrison", {"valid_card": SELF}),
    ],
)
def test_an_event_left_as_words_with_a_field_filled_otherwise_is_left(name, fields):
    """Phase filled a field the event would write, and with something else: nothing is
    written over it. With what the words say in that field, the event is typed."""
    (rec,) = copy.deepcopy(test_phase_records(name))
    (trig,) = (t for t in rec["triggers"] if isinstance(t["mode"], dict))
    said = oracle_trigger.event_of(trig["description"])
    assert said is not None
    as_said = copy.deepcopy(rec)
    (right,) = (t for t in as_said["triggers"] if isinstance(t["mode"], dict))
    right.update({field: said[field] for field in fields})
    assert oracle_dispatch.type_the_events(as_said)
    trig.update(fields)
    was = copy.deepcopy(rec)
    assert not oracle_dispatch.type_the_events(rec)
    assert rec == was


def _untold(name: str) -> tuple[dict, dict]:
    """``name``, whose one event phase reads, as if phase had left it as words."""
    (rec,) = copy.deepcopy(test_phase_records(name))
    (trig,) = rec["triggers"]
    said = oracle_trigger.event_of(trig["description"])
    assert said is not None
    trig.update(dict.fromkeys(said), mode={"Unknown": trig["description"]})
    trig["damage_kind"] = "Any"
    return rec, trig


# invariant: what phase writes at rest never kept an event as words; it must not now
# that a filled field does
@pytest.mark.parametrize("name", ["Abomination of Gudul", "Curiosity", "Blight"])
def test_any_kind_of_damage_beside_an_event_left_as_words_says_nothing(name):
    """Combat damage, damage and none spoken of: phase's own trigger comes back."""
    rec, _trig = _untold(name)
    assert oracle_dispatch.type_the_events(rec)
    assert [rec] == test_phase_records(name)


@pytest.mark.parametrize("name", ["Abomination of Gudul", "Curiosity"])
def test_another_kind_of_damage_beside_an_event_left_as_words_keeps_it(name):
    rec, trig = _untold(name)
    trig["damage_kind"] = "NoncombatOnly"
    assert not oracle_dispatch.type_the_events(rec)


#: A line of the table for a trigger's own field, as a slice would write it.
ON_A_HEAD = assembly.WriteOver(
    ("dies",), assembly.TRIGGER, "valid_card", "Typed", ("SelfRef",)
)


def _sengir(**wrong: object) -> tuple[dict, dict]:
    rec = restore_renamed_shapes(test_phase_records("Sengir Vampire")[0])
    (trig,) = rec["triggers"]
    trig.update(wrong)
    return rec, trig


def test_a_rule_that_names_the_trigger_writes_its_field():
    """The event says whom it is of, phase has the card itself: that field and no
    other."""
    right, _trig = _sengir()
    rec, _trig = _sengir(valid_card=SELF)
    beside = oracle_dispatch.beside_events(rec, (ON_A_HEAD,))
    assert assembly.put_down(beside)
    assert rec == right


@pytest.mark.parametrize(
    "more", [{"destination": "Exile"}, {"condition": None}, {"mode": "Attacks"}]
)
def test_a_head_wrong_in_a_second_field_is_left(more):
    rec, _trig = _sengir(valid_card=SELF, **more)
    was = copy.deepcopy(rec)
    (one,) = oracle_dispatch.beside_events(rec, (ON_A_HEAD,))
    assert one.to_write == []
    assert len(one.differ) == 2
    assert not assembly.put_down([one])
    assert rec == was


# ── Words of their own: a chapter, an "otherwise", a quoted ability ──────────


FROM_THE_COLD = (
    "Create a Treasure token. Then if you control four or more Treasures, sacrifice ~. "
    "If you do, create a 6/6 red Dragon creature token with flying."
)
QUOTED = (
    "{T}: Target creature you control gets +1/+0 until end of turn. Activate only as a "
    "sorcery."
)


def _place(rec: dict, words: str) -> walk.Place:
    (found,) = (p for p in walk.places(rec) if p.own and p.words == words)
    return found


@pytest.mark.parametrize(
    ("name", "words"),
    [
        ("History of Benalia", "Knights you control get +2/+1 until end of turn."),
        (
            "The Misty Mountains Cold",  # "this Saga" is "~", its reminder is gone
            FROM_THE_COLD,
        ),
        ("The Eldest Reborn", "Each opponent discards a card."),
        ("Zurgo Stormrender", "each opponent loses 1 life."),
        ("Giant Opportunity", "create three Food tokens."),
        (
            "Angelic Sell-Sword",
            QUOTED,
        ),
    ],
)
def test_a_deeper_body_is_read_from_its_own_words(name, words):
    """The same reader one step deeper, and it reads what phase has."""
    (rec, *_faces) = test_phase_records(name)
    places = [p for p in walk.places(rec) if p.own and p.words == words]
    assert places
    assert all(assembly.all_said(place) == [] for place in places)


def test_a_chapter_is_found_by_its_symbols():
    words = "I, II — Draw a card.\nIII — Scry 2.\nWhenever you scry, draw a card."
    assert [doc.chapter(words, n) for n in (1, 2, 3, 4)] == [
        "Draw a card.",
        "Draw a card.",
        "Scry 2.",
        None,
    ]


def test_two_sentences_that_open_so_leave_nothing_told():
    once = "If you do, draw a card. Otherwise, scry 1."
    assert doc.otherwise(once) == "scry 1."
    assert doc.otherwise(f"{once} {once}") is None
    assert doc.otherwise("Draw a card.") is None


OF_EACH = assembly.WriteOver(
    ("opponent",),
    assembly.BODY,
    "player_scope",
    "Opponent",
    (assembly.DROPPED,),
)
SO_LONG = assembly.WriteOver(
    ("until",),
    assembly.BODY,
    "duration",
    "UntilEndOfTurn",
    (assembly.DROPPED,),
)


@pytest.mark.parametrize(
    ("name", "words", "line", "second"),
    [
        (
            "The Eldest Reborn",
            "Each opponent discards a card.",
            OF_EACH,
            {"count": {"type": "Fixed", "value": 2}},
        ),
        (
            "Zurgo Stormrender",
            "each opponent loses 1 life.",
            OF_EACH,
            {"amount": {"type": "Fixed", "value": 2}},
        ),
        (
            "Angelic Sell-Sword",
            QUOTED,
            SO_LONG,
            {"target": SELF},
        ),
    ],
)
def test_a_rule_writes_in_a_deeper_body_too(name, words, line, second):
    """One field dropped is written back, and with a second one wrong nothing is."""
    (rec, *_faces) = copy.deepcopy(test_phase_records(name))
    right = copy.deepcopy(rec)
    body = _place(rec, words).head
    body.pop(line.field)
    assert assembly.write_over(_place(rec, words), (line,))
    assert rec == right
    body.pop(line.field)
    body["effect"].update(second)
    was = copy.deepcopy(rec)
    assert not assembly.write_over(_place(rec, words), (line,))
    assert rec == was


# ── Canaries ─────────────────────────────────────────────────────────────────


@pytest.mark.retirement_canary
def test_whose_damage_is_doubled_canary():
    (rec,) = test_phase_records("Obosh, the Preypiercer")
    assert "damage_source_filter" not in rec["replacements"][0], (
        "phase types whose damage Obosh doubles: close the note to phase, and take the "
        "line of `assembly.WRITES_OVER` out"
    )


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    "name",
    [
        "Trophy Hunter",
        "Darksteel Garrison",
    ],
)
def test_an_event_phase_left_as_words_canary(name):
    was, now = _written(name)
    assert was["triggers"] != now["triggers"], (
        f"phase reads the event of {name}: close its row in our-parser-rules.tsv, and "
        "see whether `oracle_dispatch.type_the_events` has a card left"
    )
