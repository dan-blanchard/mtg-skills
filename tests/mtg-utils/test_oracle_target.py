"""Which objects a phrase says (``_card_ir/oracle/oracle_target``): real cards on which
phase left a part of the phrase out or parked it, and the near phrases that stay unread."""

import copy
import json

import pytest

from mtg_utils._card_ir.oracle import assembly, oracle_target, read_own_words
from mtg_utils._card_ir.oracle.context import PARENT, TRIGGERING, Named, ParseContext
from mtg_utils._card_ir.oracle.oracle_effect import sequence
from mtg_utils.testkit import test_phase_records


def _nodes(node: object, kind: str) -> list[dict]:
    """Every node of ``kind`` under ``node``."""
    if isinstance(node, list):
        return [one for held in node for one in _nodes(held, kind)]
    if not isinstance(node, dict):
        return []
    here = [node] if node.get("type") == kind else []
    return here + [one for held in node.values() for one in _nodes(held, kind)]


def _records(name: str) -> tuple[dict, dict]:
    rec = test_phase_records(name)[0]
    made = read_own_words(rec)
    assert made is not rec, f"nothing of {name} is read any more"
    return rec, made


def _one(name: str, effect: str) -> dict:
    """The instruction of ``name`` that is of the kind ``effect`` and not on the card
    itself, as read."""
    held = _nodes(_records(name)[1], effect)
    (one,) = [node for node in held if node["target"] != {"type": "SelfRef"}]
    return one


def _said(filt: dict) -> list[tuple[list, object, list]]:
    """The kinds of ``filt``: types, whose, properties."""
    kinds = filt.get("filters") or [filt]
    return [(k["type_filters"], k["controller"], k["properties"]) for k in kinds]


def _reads(words: str, ctx: ParseContext | None = None) -> dict | None:
    """The instruction ``words`` say, or nothing where they are not read whole."""
    read = sequence.sentence(ctx or ParseContext(), words)
    return read and read.clauses[0].body.effect


# ── One of several kinds ─────────────────────────────────────────────────────

SUSPENDED = [
    {"type": "InZone", "zone": "Exile"},
    {"type": "HasKeywordKind", "value": "Suspend"},
    oracle_target.counters(1, "GE", "time"),
]
HERE = {"type": "InZone", "zone": "Battlefield"}


def test_a_creature_that_attacks_or_blocks_or_is_tapped():
    states = ("Attacking", "Blocking", "Tapped")
    effect = _one("Sonar Strike", "DealDamage")
    assert effect["amount"] == {"type": "Fixed", "value": 4}
    assert _said(effect["target"]) == [
        (["Creature"], None, [{"type": state}]) for state in states
    ]


@pytest.mark.parametrize(
    ("name", "effect", "permanent"),
    [
        ("Venser's Diffusion", "Bounce", (["Permanent", {"Non": "Land"}], None, [])),
        ("Jhoira's Timebug", "TargetOnly", (["Permanent"], "You", [])),
        ("Shivan Sand-Mage", "PutCounter", (["Permanent"], None, [SUSPENDED[2]])),
        ("Timebender", "PutCounter", (["Permanent"], None, [SUSPENDED[2]])),
    ],
)
def test_a_suspended_card_is_a_card_in_exile(name, effect, permanent):
    """CR 702.62b: in exile, with suspend and a time counter on it."""
    types, whose, props = permanent
    owned = [{"type": "Owned", "controller": "You"}] if whose else []
    assert _said(_one(name, effect)["target"]) == [
        (types, whose, [*props, HERE]),
        (["Card"], None, [*SUSPENDED, *owned]),
    ]


def test_another_creature_or_a_token():
    effect = _one("Old Man Willow", "Sacrifice")
    assert effect["count"] == {"type": "Fixed", "value": 1}
    assert _said(effect["target"]) == [
        (["Creature"], "You", [{"type": "Another"}]),
        ([], "You", [{"type": "Token"}]),
    ]


@pytest.mark.parametrize(
    ("name", "quality", "many"),
    [
        ("Behold the Sinister Six!", "Name", {"min": 0, "max": 6}),
        ("Long Rest", "ManaValue", {"min": "X", "max": "X"}),
    ],
)
def test_targets_no_two_of_which_are_alike(name, quality, many):
    """Phase reads the cards and drops the limit on the choice."""
    before, after = _records(name)
    held = after["abilities"][0]
    *rest, limit = held["effect"]["target"]["properties"]

    assert (limit["quality"], limit["relation"]) == (quality, "DoesNotShare")
    assert limit["reference"] is None
    assert rest == before["abilities"][0]["effect"]["target"]["properties"]
    said = held["multi_target"]
    assert {
        end: n if isinstance(n, int) else n.get("value", n.get("qty", {}).get("name"))
        for end, n in said.items()
    } == many


@pytest.mark.parametrize("name", ["Rogues' Gallery", "All Suns' Dawn"])
def test_for_each_color_a_target_of_that_color(name):
    """CR 105.1: five colors; CR 601.2c: the targets are chosen together, a list as
    Decimate's."""
    _before, after = _records(name)
    chain, node = [], after["abilities"][0]
    while node and node["effect"]["target"] != {"type": "SelfRef"}:
        chain.append(node)
        node = node["sub_ability"]
    colors = [_nodes(body["effect"], "HasColor")[0]["color"] for body in chain]
    assert colors == ["White", "Blue", "Black", "Red", "Green"]
    assert all(body["multi_target"]["max"]["value"] == 1 for body in chain)
    joins = [body.get("instruction_join") for body in chain]
    (decimate,) = [r["abilities"][0] for r in test_phase_records("Decimate")]
    assert joins == [None] + 4 * [decimate["sub_ability"]["instruction_join"]]


def test_that_color_is_told_by_each_color_alone():
    words = (
        "return up to one target card of that color from your graveyard to your hand."
    )
    assert _reads("For each color, " + words) is not None
    assert _reads(words[0].upper() + words[1:]) is None
    # one target five times over is no choice for each color
    assert _reads("For each color, " + words.replace(" of that color", "")) is None
    assert _reads("For each color, destroy target creature of that color.") is None


def test_an_additional_card_is_one_card():
    rec = _records("Lord Skitter's Blessing")[1]
    draws = _nodes(rec["triggers"][1], "Draw")
    assert [draw["count"]["value"] for draw in draws] == [1]
    (draw,) = _nodes(_records("Rayne, Academy Chancellor")[1]["triggers"], "Draw")[1:]
    assert draw["count"]["value"] == 1


def test_a_mode_that_returns_cards_with_different_names():
    _before, after = _records("Drover of the Swine")
    (limit,) = _nodes(after, "SharesQuality")
    assert (limit["quality"], limit["relation"]) == ("Name", "DoesNotShare")


def test_one_target_is_not_unlike_itself():

    alike = "Return {} target creature card{} with different names from your graveyard "
    alike += "to your hand."
    assert _reads(alike.format("three", "s")) is not None
    assert _reads(alike.format("", "").replace("  ", " ")) is None
    assert _reads("Destroy each creature with different powers.") is None


def test_x_targets_are_as_many_as_was_paid():
    words = "Tap X target creatures."
    assert _reads(words) is None
    assert _reads(words, ParseContext(paid_x=True)) is not None
    assert _reads("Tap any number of target creatures.") is not None


# ── What an object is to another, and to its group ────────────────────────────


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.parametrize(
    ("name", "on"),
    [
        ("Devout Harpist", (["Creature"], None, [])),
        ("Piety Charm", (["Creature"], None, [])),
        ("Miracle Worker", (["Creature"], "You", [])),
        ("Savaen Elves", (["Land"], None, [])),
    ],
)
def test_an_aura_attached_to_a_kind_of_permanent(name, on):
    """Phase's own since v0.155.0 ("Aura attached to a creature")."""
    (held,) = [n["target"] for n in _nodes(test_phase_records(name)[0], "Destroy")]
    assert held["type_filters"] == [{"Subtype": "Aura"}]
    (prop,) = held["properties"]
    assert (prop["type"], prop["to"]["type"]) == ("AttachedTo", "Host")
    assert _said(prop["to"]["filter"]) == [on]


#: The object of the trigger's event, no target and not this card.
EVENTS = ParseContext(event=Named(TRIGGERING))


# invariant: no word of phase's says it, so it stays unread
def test_what_the_events_object_holds_is_not_read():
    """Phase's ``AttachedTo`` has a word for this card and for the target alone."""
    words = "Destroy target Aura attached to it."
    assert _reads(words, EVENTS) is None
    assert _reads(words, ParseContext(last=Named(PARENT))) is not None


# invariant: read before, and held since a mutation went unseen
@pytest.mark.parametrize("node", [PARENT, TRIGGERING])
def test_a_color_shared_with_the_target_or_with_the_events_object(node):
    words = "Destroy target creature that shares a color with it."
    held = "event" if node == TRIGGERING else "last"
    (prop,) = _reads(words, ParseContext(**{held: Named(node)}))["target"]["properties"]
    assert (prop["type"], prop["reference"]) == ("SharesQuality", node)
    assert _reads(words, ParseContext(event=Named({"type": "SelfRef"}))) is None


# ── The modes of a modal spell ───────────────────────────────────────────────


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.parametrize(
    ("name", "at", "effect"),
    [
        ("Timecrafting", 1, "PutCounter"),
        ("Dust of Moments", 0, "RemoveCounter"),
        ("Dust of Moments", 1, "PutCounterAll"),
    ],
)
def test_a_mode_of_a_modal_spell_is_read_from_the_cards_own_words(name, at, effect):
    """Phase has a mode's words in ``modal.mode_descriptions`` and not on its ability."""
    before, after = _records(name)
    assert before["abilities"][at]["description"] is None
    assert after["abilities"][at]["effect"]["type"] == effect


# invariant: the way in to the modes must not open here
def test_a_mode_is_not_read_where_phase_counts_the_modes_otherwise():
    rec = copy.deepcopy(test_phase_records("Piety Charm")[0])
    rec["modal"]["mode_descriptions"].append("Draw a card.")
    assert read_own_words(rec) == rec


def test_time_counters_leave_each_permanent_and_each_suspended_card():
    """CR 702.62b says which cards are suspended."""
    effect = _one("Dust of Moments", "RemoveCounter")
    assert (effect["count"]["value"], effect["scope"]) == (2, {"type": "All"})
    assert _said(effect["target"]) == [
        (["Permanent"], None, [HERE]),
        (["Card"], None, SUSPENDED),
    ]
    assert _reads("Destroy target permanent and each suspended card.") is None
    words = "Remove a +1/+1 counter from each of up to two target creatures."
    assert _reads(words) is None
    assert "scope" not in _reads("Remove a time counter from target permanent.")


def test_an_equipment_attached_to_the_creature_that_deals_damage():
    """Shackles of Treachery grants it: "it" is the creature that has the ability."""
    effect = _one("Shackles of Treachery", "Destroy")
    held = {"type": "AttachedTo", "to": {"type": "Source"}}
    assert _said(effect["target"]) == [([{"Subtype": "Equipment"}], None, [held])]


def test_a_creature_with_the_least_toughness_is_picked_and_no_target():
    """CR 115.10a: "choose" alone names no target."""
    _before, after = _records("Penregon Besieged")
    body = after["triggers"][0]["execute"]
    ((_kinds, whose, (least,)),) = _said(body["effect"]["target"])
    # one of the group is theirs, as the group is: it can't be aimed at your own
    assert (body["effect"]["type"], whose) == ("TargetOnly", "Opponent")
    assert body["target_choice_timing"] == "Resolution"
    assert (least["stat"], least["comparator"]) == ("Toughness", "EQ")
    among = least["value"]["qty"]
    assert (among["function"], among["property"]) == ("Min", "Toughness")
    assert _said(among["source"]["filter"]) == [(["Creature"], "Opponent", [])]


def test_a_creature_is_chosen_where_you_discarded():
    _before, after = _records("Azra Oddsmaker")
    picked = after["triggers"][0]["execute"]["sub_ability"]
    assert picked["effect"]["type"] == "TargetOnly"
    assert _said(picked["effect"]["target"]) == [(["Creature"], None, [])]
    assert picked["target_choice_timing"] == "Resolution"
    assert picked["condition"]["signal"] == "OptionalEffectPerformed"


# ── Where a card lies, and when it was put there ─────────────────────────────


def _lies(zone: str, **put: str) -> list[dict]:
    came = {"type": "ZoneChangedThisTurn", **put, "to": zone}
    return [{"type": "InZone", "zone": zone}, came]


def test_a_card_that_was_put_there_this_turn():
    """Abyssal Harvester: phase had no word of when the card came, and the exile last
    until end of turn."""
    before, after = _records("Abyssal Harvester")
    was, now = (rec["abilities"][0] for rec in (before, after))
    assert (was["duration"], now["duration"]) == ("UntilEndOfTurn", None)
    assert _said(was["effect"]["target"])[0][2] == _lies("Graveyard")[:1]
    assert _said(now["effect"]["target"]) == [(["Creature"], None, _lies("Graveyard"))]
    assert was["sub_ability"] == now["sub_ability"]


def test_a_card_put_there_from_your_graveyard_is_yours():
    """Soovril, Patient Antiquarian; a card lies in its owner's graveyard (CR 400.3)."""
    effect = _one("Soovril, Patient Antiquarian", "PutCounter")
    here = _lies("Exile", **{"from": "Graveyard"})
    ((types, whose, props),) = _said(effect["target"])
    assert (types, whose) == (["Card", {"Non": "Land"}], None)
    assert props == [*here, {"type": "Owned", "controller": "You"}]


@pytest.mark.parametrize(
    ("name", "words"),
    [
        ("Disposal Mummy", "Exile target card from an opponent's graveyard."),
        ("Ruin Rat", "Exile target card from an opponent's graveyard."),
        (
            "Captain N'ghathrod",
            (
                "Choose target artifact or creature card in an opponent's graveyard that "
                "was put there from their library this turn."
            ),
        ),
        (
            "Grim Return",
            (
                "Choose target creature card in a graveyard that was put there from the "
                "battlefield this turn."
            ),
        ),
        (
            "Night Nurse, Healer of Heroes",
            (
                "Choose target permanent card in your graveyard that was put there from "
                "anywhere this turn."
            ),
        ),
    ],
)
def test_where_a_card_came_from_is_written_as_phase_writes_it(name, words):
    ours = _reads(words)
    assert ours is not None
    (theirs,) = _nodes(test_phase_records(name), ours["type"])
    assert assembly._same(ours, theirs)


APART = {
    "type": "SharesQuality",
    "quality": "Power",
    "reference": None,
    "relation": "DoesNotShare",
}


def test_a_set_of_creatures_with_different_mana_values():
    execute = _records("Running Is Useless")[1]["triggers"][0]["execute"]
    held = execute["effect"]
    assert held["type"] == "ChooseObjectsIntoTrackedSet"
    (limit,) = _nodes(held, "SharesQuality")
    assert (limit["quality"], limit["relation"]) == ("ManaValue", "DoesNotShare")
    assert execute["sub_ability"]["effect"]["type"] == "Destroy"


@pytest.mark.parametrize("name", ["Sigarda's Vanguard", "Sigardian Zealot"])
def test_a_set_of_creatures_with_different_powers(name):
    """No target (CR 115.10a): a set you choose, of any number, no two alike."""
    before, after = _records(name)
    body = after["triggers"][0]["execute"]
    effect = body["effect"]
    assert effect["type"] == "ChooseObjectsIntoTrackedSet"
    assert (effect["min"], effect["max"]) == (0, None)
    assert effect["chooser"] == {"type": "Controller"}
    assert _said(effect["filter"]) == [(["Creature"], None, [APART])]
    # phase kept "any number of" as a number of targets: it is the set's
    old = before["triggers"][0]["execute"]
    assert old["multi_target"] == {"min": 0, "max": None}
    assert body["multi_target"] is None
    # what is done to the set stays as phase has it
    assert body["sub_ability"] == old["sub_ability"]


# invariant: read before; only the helper of these tests changed
@pytest.mark.parametrize(
    ("words", "held"),
    [
        (
            "Destroy target creature with an odd mana value.",
            {"type": "ManaValueParity", "parity": {"type": "Fixed", "value": "Odd"}},
        ),
        # phase has "less than" as one less, or fewer
        (
            "Destroy target creature with power less than ~'s power.",
            {
                "type": "PtComparison",
                "stat": "Power",
                "scope": "Current",
                "comparator": "LE",
                "value": {
                    "type": "Offset",
                    "inner": {
                        "type": "Ref",
                        "qty": {"type": "Power", "scope": {"type": "Source"}},
                    },
                    "offset": -1,
                },
            },
        ),
    ],
)
def test_a_size_of_its_own_and_one_beside_another(words, held):
    effect = _reads(words)
    assert effect is not None
    assert _said(effect["target"]) == [(["Creature"], None, [held])]


@pytest.mark.parametrize(
    ("near", "read"),
    [
        # all three at once, or two said of the creature as a whole
        (
            "Destroy target attacking, blocking, and tapped creature.",
            "Destroy target attacking, blocking, or tapped creature.",
        ),
        (
            "Destroy target tapped, attacking creature.",
            "Destroy target tapped or attacking creature.",
        ),
        # a suspended permanent is none, and two phrases are not one
        (
            "Destroy target creature or suspended permanent.",
            "Destroy target creature or suspended card.",
        ),
        (
            "Destroy target permanent and suspended card.",
            "Destroy target permanent or suspended card.",
        ),
        (
            "Destroy target permanent or suspended card an opponent owns.",
            "Destroy target permanent or suspended card you own.",
        ),
        (
            "Sacrifice another creature and a token.",
            "Sacrifice another creature or a token.",
        ),
        (
            "Sacrifice another creature or two tokens.",
            "Sacrifice an artifact or another creature.",
        ),
        # counters are no mana value, and an even power is none
        (
            "Destroy target creature with an even power.",
            "Destroy target creature with an even mana value.",
        ),
        (
            "Destroy target creature with an even number of counters on it.",
            "Destroy target creature with a counter on it.",
        ),
        # when and from where it was put there, and whose that place is
        (
            "Exile target card from a graveyard that was put there last turn.",
            "Exile target card from a graveyard that was put there this turn.",
        ),
        (
            "Exile target card from a graveyard that was put there.",
            "Exile target card from a graveyard that was put there this turn.",
        ),
        (
            "Exile target card from a graveyard that was not put there this turn.",
            "Exile target card from a graveyard that was put there this turn.",
        ),
        (
            (
                "Choose target card in a graveyard that was put there from their library "
                "this turn."
            ),
            (
                "Choose target card in an opponent's graveyard that was put there from "
                "their library this turn."
            ),
        ),
        (
            (
                "Choose target card in a graveyard that was discarded or put there from a "
                "library this turn."
            ),
            (
                "Choose target card in a graveyard that was put there from a library this "
                "turn."
            ),
        ),
        (
            (
                "Choose target card in an opponent's graveyard that was put there from "
                "your library this turn."
            ),
            (
                "Choose target card in a graveyard that was put there from your library "
                "this turn."
            ),
        ),
        (
            "Destroy target creature that was put there this turn.",
            "Destroy target creature with a counter on it.",
        ),
        # as great as another's is not the most of a group
        (
            "Destroy target creature with the greatest power.",
            "Destroy target creature with the greatest power among creatures.",
        ),
        (
            "Choose a creature with the least toughness or tied for least toughness.",
            "Choose a creature with the least toughness among creatures you control.",
        ),
        (
            "Destroy target creature with power less than its power.",
            "Destroy target creature with power less than ~'s power.",
        ),
        # what holds it was not named, or is another card's
        (
            "Destroy target Equipment attached to it.",
            "Destroy target Equipment attached to ~.",
        ),
        (
            "Destroy target Equipment attached to a creature or land.",
            "Destroy target Equipment attached to ~.",
        ),
        # phase has another choice for a card that lies in a zone, and for several
        ("Choose a creature card in your graveyard.", "Choose a creature you control."),
        ("Choose two creatures you control.", "Choose a creature you control."),
        # a set says how many, and by what no two of it are alike
        (
            "Choose any number of creatures.",
            "Choose any number of creatures with different powers.",
        ),
        (
            "Choose any number of creatures with different toughnesses.",
            "Choose any number of creatures with different names.",
        ),
        (
            "Choose any number of artifacts and creatures with different names.",
            "Choose any number of artifact creatures with different names.",
        ),
        # a card says where it lies: from a graveyard alone it goes home, by a move of
        # its own, and never with the suspended ones
        (
            "Return target creature card to its owner's hand.",
            "Return target creature card from your graveyard to its owner's hand.",
        ),
        (
            "Return target creature or suspended card in a graveyard to its owner's hand.",
            "Return target creature or suspended card to its owner's hand.",
        ),
    ],
)
def test_a_near_phrase_is_not_read(near, read):
    assert _reads(read) is not None
    assert _reads(near) is None


def test_a_number_that_no_body_names_does_not_stop_the_write():
    """Phase numbers the choice it lost as a player's. A body that names the number
    speaks of that choice, and then the two readings differ in more."""
    rec = test_phase_records("Sonar Strike")[0]
    assert read_own_words(copy.deepcopy(rec)) != rec
    (first,) = [body for body in rec["abilities"] if body["effect"]]
    number = first["declares_chosen_group"]
    assert number
    first["sub_ability"]["player_scope"] = {"type": "DeclaredPlayers", "group": number}
    before = json.dumps(rec)
    assert json.dumps(read_own_words(rec)) == before


def test_an_instruction_that_reads_the_numbered_choice_stops_the_write():
    """Heated Argument's rider names the creature chosen first by
    ``reads_chosen_group``, where others name it by ``group``."""
    (argument,) = test_phase_records("Heated Argument")
    body = argument["abilities"][0]
    (number, rider) = body["declares_chosen_group"], body["sub_ability"]["sub_ability"]
    assert rider["reads_chosen_group"] == number
    rec = test_phase_records("Sonar Strike")[0]
    (first,) = [body for body in rec["abilities"] if body["effect"]]
    first["sub_ability"]["reads_chosen_group"] = first["declares_chosen_group"]
    before = json.dumps(rec)
    assert json.dumps(read_own_words(rec)) == before


# invariant: the law stood; a mutation of it went unseen
def test_what_one_kind_leaves_open_is_a_difference_unless_we_say_several():
    """One kind in the place of several says nothing by a field at rest; one kind in the
    place of ONE does: "whose" left open is not "yours"."""
    phases = {"type": "Typed", "type_filters": ["Creature"], "controller": None}
    ours = {**phases, "controller": "You"}
    assert assembly._apart_in(ours, phases) == ["controller"]
    assert assembly._apart_in({"type": "Or", "filters": [ours]}, phases) == []


# ── What phase reads itself one day ──────────────────────────────────────────


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("line", "names"),
    [
        ("Or", ("Sonar Strike", "Venser's Diffusion", "Jhoira's Timebug")),
        ("parked", ("Shivan Sand-Mage", "Timebender", "Old Man Willow")),
        ("parked", ("Shackles of Treachery", "Penregon Besieged", "Azra Oddsmaker")),
        ("parked", ("Sigarda's Vanguard", "Sigardian Zealot", "Running Is Useless")),
        ("dropped", ("Abyssal Harvester", "Soovril, Patient Antiquarian")),
        ("dropped", ("Behold the Sinister Six!", "Long Rest", "Drover of the Swine")),
        ("parked", ("Dust of Moments", "Timecrafting")),
        ("parked", ("Rogues' Gallery", "All Suns' Dawn")),
        ("parked", ("Lord Skitter's Blessing", "Rayne, Academy Chancellor")),
    ],
)
def test_which_objects_canary(line, names):
    """Fails once phase reads one of them itself: look at the arm again, and take its
    line out of ``assembly.WRITES_OVER`` where no other card needs it."""
    for name in names:
        before, _after = _records(name)
        unread = "Unimplemented" in json.dumps(before)
        assert unread == (line == "parked"), name
