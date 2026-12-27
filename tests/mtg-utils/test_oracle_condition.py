"""The conditions our own parser reads (``_card_ir/oracle/oracle_condition.py``): each
kind on real cards, and beside it the sentences one word away that it must refuse."""

import json

import pytest

from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._card_ir.oracle import read_own_words
from mtg_utils._card_ir.oracle.oracle_condition import type_unread_conditions
from mtg_utils.testkit import test_card, test_phase_records

FIELDS = ("abilities", "triggers", "static_abilities", "replacements")


def _changed(name: str) -> list[tuple[dict, dict]]:
    """Each ability of ``name`` a rule changes, before and after."""
    out = []
    for rec in test_phase_records(name):
        made = read_own_words(rec)
        for field in FIELDS:
            both = zip(rec.get(field) or (), made.get(field) or (), strict=True)
            out += [(a, b) for a, b in both if a != b]
    return out


def _conditions(node: object) -> list[dict]:
    """Every condition of ``node``, the outermost first."""
    if isinstance(node, list):
        return [found for held in node for found in _conditions(held)]
    if not isinstance(node, dict):
        return []
    own = [node["condition"]] if isinstance(node.get("condition"), dict) else []
    return own + [found for held in node.values() for found in _conditions(held)]


def _new(name: str) -> dict:
    """The one condition a rule puts on ``name``."""
    ((before, after),) = _changed(name)
    found = _conditions(after)
    (condition, *_inner) = [c for c in found if c not in _conditions(before)]
    return condition


def _parked(words: str) -> dict:
    effect = {"type": "Unimplemented", "name": "x", "description": words}
    held = {"sub_ability": None, "condition": None, "optional": False}
    return {"kind": "Spell", "effect": effect, "description": None, **held}


SELF = {"type": "SelfRef"}


def _triggered(event: str, words: str, **about) -> dict | None:
    """What stands on a trigger whose instruction phase parked: its record as read, or
    nothing where it stays parked."""
    trig = {
        "mode": "ChangesZone",
        "execute": _parked(words),
        "valid_card": SELF,
        "description": f"{event}, {words}",
        "constraint": None,
        "condition": None,
        "optional": False,
        **about,
    }
    rec = {"triggers": [trig]}
    read = read_own_words(rec)
    return None if read is rec else read["triggers"][0]


def _condition_of(event: str, words: str, **about) -> dict | None:
    """The trigger's own condition (CR 603.4) in a sentence phase parked."""
    read = _triggered(event, words, **about)
    return read and read["condition"]


def _static(words: str, text: str, **condition) -> dict:
    """A static ability whose condition phase left as ``text``."""
    left = {"type": "Unrecognized", "text": text}
    held = {"condition": {**condition, "condition": left} if condition else left}
    return {"static_abilities": [{"modifications": [], "description": words, **held}]}


def _of(*types: object, **properties) -> dict:
    return {
        "type": "Typed",
        "type_filters": list(types),
        "controller": properties.get("controller"),
        "properties": properties.get("properties", []),
    }


# ── <object> is <state>, is a <kind> ─────────────────────────────────────────

TAPS = {"mode": "Taps"}
DRAWS = "draw a card."


def _attached(kind: str) -> dict:
    held = _of(properties=[{"type": "HasAttachment", "kind": kind}])
    return {"type": "SourceMatchesFilter", "filter": held}


def test_a_trigger_asks_whether_its_card_is_enchanted_or_equipped():
    assert _new("Warchanter Skald") == {
        "type": "Or",
        "conditions": [_attached("Aura"), _attached("Equipment")],
    }


@pytest.mark.parametrize("name", ["Trail of Mystery", "Salt Road Ambushers"])
def test_a_trigger_asks_of_what_kind_its_events_object_is(name):
    """Phase's ``build_event_object_subtype_condition``: an event that moves nothing is
    asked of its object as it stands."""
    about = {"type": "EventObjectMatchesFilter", "filter": _of("Creature")}
    assert _new(name) == about


def test_a_static_ability_has_words_of_its_own_for_what_is_attached():
    assert _new("Kosei, Penitent Warlord") == {
        "type": "And",
        "conditions": [
            {"type": "SourceIsEnchanted"},
            {"type": "SourceIsEquipped"},
            {"type": "HasCounters", "counters": {"type": "Any"}, "minimum": 1},
        ],
    }


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("if it's equipped", _attached("Equipment")),
        ("if ~ is enchanted", _attached("Aura")),
        ("if it isn't enchanted", {"type": "Not", "condition": _attached("Aura")}),
        (
            "if it isn't enchanted or equipped",
            {
                "type": "And",
                "conditions": [
                    {"type": "Not", "condition": _attached("Aura")},
                    {"type": "Not", "condition": _attached("Equipment")},
                ],
            },
        ),
        # one word away
        ("unless it's equipped", None),
        ("if it was equipped", None),
        ("if it's attached", None),
        ("if it's equipped with a Sword", None),
        ("if it's enchanted, equipped", None),
        ("if it's enchanted by two or more Auras", None),
        ("if that creature is equipped", None),
        ("if it's enchanted or equipped and tapped", None),
    ],
)
def test_what_is_asked_of_the_card_itself(words, read):
    assert _condition_of("Whenever ~ becomes tapped", f"{words}, {DRAWS}", **TAPS) == (
        read
    )


@pytest.mark.parametrize(
    ("words", "kinds"),
    [
        ("if it's a creature", _of("Creature")),
        ("if it's an artifact", _of("Artifact")),
        # one word away
        ("if it was a creature", None),
        ("if it's a creature you control", None),
        ("if it's a creature with flying", None),
        ("if it's the creature", None),
        ("if they're creatures", None),
    ],
)
def test_what_kind_the_events_object_is(words, kinds):
    permanent = _of("Permanent", controller="You")
    about = {"mode": "TurnFaceUp", "valid_card": permanent}
    event = "Whenever a permanent you control is turned face up"
    read = _condition_of(event, f"{words}, {DRAWS}", **about)
    assert (read and read["filter"]) == kinds


def test_an_object_a_zone_change_moved_is_asked_as_it_went():
    """ "When ~ dies, if it's an artifact": the object as the event had it."""
    went = {"origin": "Battlefield", "destination": "Graveyard"}
    read = _condition_of("When ~ dies", f"if it's an artifact, {DRAWS}", **went)
    kind = {"filter": _of("Artifact")}
    assert read == {"type": "ZoneChangeObjectMatchesFilter", **went, **kind}


# ── X, and the mana that was spent ───────────────────────────────────────────


def _count(qty: dict, comparator: str, value: int) -> dict:
    bound = {"type": "Fixed", "value": value}
    lhs = {"type": "Ref", "qty": qty}
    return {"lhs": lhs, "comparator": comparator, "rhs": bound}


PAID_X = {"type": "CostXPaid"}
SPENT_BLUE = {
    "type": "ManaColorSpent",
    "color": {"type": "ManaSymbol", "color": "Blue"},
}
NO_COLOR = {"type": "ManaSpentCondition", "text": "{C} was spent to cast it"}


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("if X is 5 or more", _count(PAID_X, "GE", 5)),
        ("if X is 2", _count(PAID_X, "EQ", 2)),
        ("if X was 5 or greater", _count(PAID_X, "GE", 5)),
        ("if {U} was spent to cast it", {**SPENT_BLUE, "minimum": 1}),
        ("if {U}{U} was spent to cast ~", {**SPENT_BLUE, "minimum": 2}),
        (
            "if {U} wasn't spent to cast it",
            {"type": "Not", "condition": {**SPENT_BLUE, "minimum": 1}},
        ),
        ("if {C} was spent to cast it", NO_COLOR),
        ("if {C} wasn't spent to cast it", {"type": "Not", "condition": NO_COLOR}),
        # one word away
        ("if X was greater", None),
        ("if X is 5 or more this turn", None),
        ("if X is greater", None),
        ("if {U} was spent to activate it", None),
        ("if {U} or {B} was spent to cast it", None),
        ("if {X} was spent to cast it", None),
        ("if only {U} was spent to cast it", None),
    ],
)
def test_what_was_paid(words, read):
    asked = _condition_of("When ~ enters", f"{words}, {DRAWS}")
    if read and "lhs" in read:
        read = {"type": "QuantityComparison", **read}
    assert asked == read


# ── <player> controls <how many> <kind>, <kind> is in your graveyard ─────────


def _there(kind: dict | str, controller: str, zone: str, *more: dict) -> dict:
    held = [*more, {"type": "InZone", "zone": zone}]
    return _of(kind, controller=controller, properties=held)


def test_whose_upkeep_it_is_whose_permanents_are_counted():
    """ "At the beginning of each player's upkeep, if that player controls a Plains"."""
    plains = _there({"Subtype": "Plains"}, "ScopedPlayer", "Battlefield")
    assert _new("Spiritual Sanctuary") == {"type": "ControlsType", "filter": plains}
    ((_before, after),) = _changed("Spiritual Sanctuary")
    assert after["execute"]["effect"]["player"] == {"type": "ScopedPlayer"}
    nonblack = {"type": "NotColor", "color": "Black"}
    asked = _new("Urborg Stalker")["filter"]
    assert asked["type_filters"] == ["Permanent", {"Non": "Land"}]
    assert asked["controller"] == "ScopedPlayer"
    assert nonblack in asked["properties"]


@pytest.mark.parametrize(
    ("name", "kinds"),
    [
        ("Windwright Mage", ["Artifact"]),
        ("Vengeful Firebrand", [{"Subtype": "Warrior"}]),
        ("Bloodfire Enforcers", ["Instant", "Sorcery"]),
    ],
)
def test_a_card_that_is_in_your_graveyard(name, kinds):
    """As phase writes "there's a Lesson card in your graveyard" (First-Time Flyer)."""

    def one(kind) -> dict:
        qty = {"type": "ZoneCardCount", "zone": "Graveyard", "scope": "Controller"}
        counted = {**qty, "card_types": [kind]}
        return {"type": "QuantityComparison", **_count(counted, "GE", 1)}

    held = [
        s["condition"]
        for s in test_phase_records("First-Time Flyer")[0]["static_abilities"]
    ]
    assert one({"Subtype": "Lesson"}) in held
    asked = [one(kind) for kind in kinds]
    both = {"type": "And", "conditions": asked}
    assert _new(name) == (both if asked[1:] else asked[0])


def test_a_card_you_own_in_exile_that_has_an_adventure():
    asked = _new("Howling Galefang")
    assert asked["type"] == "IsPresent"
    assert [p["type"] for p in asked["filter"]["properties"]] == [
        "Owned",
        "InZone",
        "HasAdventure",
    ]


YOURS = _there("Creature", "You", "Battlefield", {"type": "EnchantedBy"})


def test_who_controls_the_enchanted_creature():
    assert _new("Mishra's Domination") == {"type": "IsPresent", "filter": YOURS}


def test_what_an_otherwise_says_is_denied_and_twice_is_not():
    """Dog Umbra: phase denies the condition for the ability behind "Otherwise", and
    another player's control of the creature is that you have none."""
    text = "another player controls enchanted creature"
    words = f"As long as {text}, it can't attack. Otherwise, ~ has flying."
    rec = _static(words, text, type="Not")
    assert type_unread_conditions(rec)
    condition = rec["static_abilities"][0]["condition"]
    assert condition == {"type": "IsPresent", "filter": YOURS}
    # without an "Otherwise" nothing says why phase denies it
    alone = _static(f"As long as {text}, it can't attack.", text, type="Not")
    assert not type_unread_conditions(alone)


UPKEEP = {"mode": "Phase", "valid_card": None, "valid_target": {"type": "Player"}}


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("if that player controls an artifact", "ControlsType"),
        ("if that player controls three or more lands", "QuantityComparison"),
        ("if that player doesn't control an artifact", "QuantityComparison"),
        ("if you don't control an artifact", "QuantityComparison"),
        ("if an opponent controls an artifact", "ControlsType"),
        ("if there are seven or more cards in your graveyard", "QuantityComparison"),
        ("if an artifact card is in your graveyard", "QuantityComparison"),
        # one word away
        ("if that player controlled an artifact", None),
        ("if that player controls an artifact and a creature", None),
        ("if an opponent controls three or more lands", None),
        ("if they control an artifact", None),
        ("if a player controls an artifact", None),
        ("if that player controls the artifact", None),
        ("if you don't control three or more lands", None),
        ("if an artifact card is in a graveyard", None),
        ("if an artifact is in your graveyard", None),
        ("if an artifact card was in your graveyard", None),
        ("if there are cards in your graveyard", None),
    ],
)
def test_who_controls_what_and_what_lies_in_a_graveyard(words, read):
    event = "At the beginning of each player's upkeep"
    asked = _condition_of(event, f"{words}, {DRAWS}", **UPKEEP)
    assert (asked and asked["type"]) == read


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("they gain 1 life.", True),
        ("they lose 1 life.", True),
        ("they gains 1 life.", False),
        ("they gain control of ~.", False),
    ],
)
def test_they_are_the_player_the_event_names(words, read):
    event = "At the beginning of each player's upkeep"
    said = f"if that player controls an artifact, {words}"
    assert (_triggered(event, said, **UPKEEP) is not None) == read
    # an event that names no player leaves "they" untold
    assert _triggered("When ~ enters", f"if you control an artifact, {words}") is None


# ── This card is exiled [with a <kind> counter on it] ────────────────────────


def _in_exile(kind: str) -> dict:
    held = {"type": "OfType", "data": kind}
    counted = {"type": "HasCounters", "counters": held, "minimum": 1}
    return {
        "type": "And",
        "conditions": [{"type": "SourceInZone", "zone": "Exile"}, counted],
    }


def test_a_card_that_waits_in_exile_with_counters():
    """It triggers where its card is asked to be (CR 113.6k), and what brings it back
    takes it from there."""
    ((_before, after),) = _changed("Darigaaz Reincarnated")
    assert after["condition"] == _in_exile("egg")
    assert after["trigger_zones"] == ["Exile"]
    taken = after["execute"]["effect"]
    assert (taken["type"], taken["counter_type"], taken["target"]) == (
        "RemoveCounter",
        "egg",
        SELF,
    )
    back = after["execute"]["sub_ability"]
    asked = _count({"type": "CountersOn", "scope": {"type": "Source"}}, "EQ", 0)
    asked["lhs"]["qty"]["counter_type"] = "egg"
    assert back["condition"] == {"type": "QuantityCheck", **asked}
    moved = back["effect"]
    assert (moved["origin"], moved["destination"]) == ("Exile", "Battlefield")


def test_no_more_counters_and_what_each_player_returns():
    ((_before, after),) = _changed("All Hallow's Eve")
    assert after["condition"] == _in_exile("scream")
    away = after["execute"]["sub_ability"]
    assert (away["effect"]["origin"], away["effect"]["destination"]) == (
        "Exile",
        "Graveyard",
    )
    back = away["sub_ability"]
    whose = {"type": "Owned", "controller": "ScopedPlayer"}
    there = {"type": "InZone", "zone": "Graveyard"}
    assert back["effect"]["target"] == _of("Creature", properties=[whose, there])
    assert back["player_scope"] == {"type": "All"}


@pytest.mark.parametrize(
    "name", ["Twilight's Call", "Roar of Reclamation", "Inys Haen", "Orzhova"]
)
def test_what_each_player_returns_as_phase_reads_it(name):
    """The same sentence on cards phase reads whole."""
    bodies = [
        body
        for rec in test_phase_records(name)
        for held in (rec["abilities"], [t["execute"] for t in rec["triggers"]])
        for body in held
    ]
    (typed,) = [b for b in bodies if b["effect"]["type"] == "ChangeZoneAll"]
    kind = typed["effect"]["target"]["type_filters"][0].lower()
    words = f"each player returns all {kind} cards from their graveyard"
    ours = _triggered("When ~ enters", f"{words} to the battlefield.")
    assert ours is not None
    body = ours["execute"]
    assert body["player_scope"] == typed["player_scope"]
    assert body["effect"]["target"] == typed["effect"]["target"]


@pytest.mark.parametrize("name", ["Homarid", "Tidal Influence"])
def test_there_are_so_many_counters_on_it(name):
    tide = {"type": "OfType", "data": "tide"}
    one = {"type": "HasCounters", "counters": tide, "minimum": 1, "maximum": 1}
    assert _new(name) == one


EXILED = {"type": "SourceInZone", "zone": "Exile"}


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("this card is exiled", EXILED),
        ("~ is in exile", EXILED),
        ("this card is in your graveyard", {**EXILED, "zone": "Graveyard"}),
        ("this card is exiled with an egg counter on it", _in_exile("egg")),
        # one word away
        ("this card isn't exiled", None),
        ("this card was exiled", None),
        ("this card is exiled face down", None),
        ("this card is exiled with an egg counter", None),
        ("another card is exiled", None),
        ("this card is in a graveyard", None),
        ("this card is suspended", None),
    ],
)
def test_where_the_card_itself_is(words, read):
    event, about = "At the beginning of your upkeep", {"mode": "Phase"}
    said = f"if {words}, {DRAWS}"
    assert _condition_of(event, said, **about, valid_card=None) == read


def test_a_card_is_put_somewhere_only_from_the_zone_it_was_asked_in():
    about = {"mode": "Phase", "valid_card": None}
    event = "At the beginning of your upkeep"
    put = "put it onto the battlefield."
    read = _triggered(event, f"if this card is exiled, {put}", **about)
    assert read is not None
    assert read["execute"]["effect"]["origin"] == "Exile"
    assert _triggered(event, f"if ~ is tapped, {put}", **about) is None


# ── Who controls the most ────────────────────────────────────────────────────


def _leaders(kind: dict) -> dict:
    """Phase's players that control the most of a kind, as it writes "each player who
    controls the most creatures"."""
    most = {"type": "ControlledByEachPlayer", "filter": kind, "aggregate": "Max"}
    return {
        "type": "ControlsCount",
        "relation": {"type": "All"},
        "filter": kind,
        "comparator": "GE",
        "count": {"type": "Ref", "qty": most},
    }


def test_the_players_with_the_most_are_phases_own():
    """No Witnesses and Tectonic Hellion, which phase reads whole."""
    for name, kind in (("No Witnesses", "Creature"), ("Tectonic Hellion", "Land")):
        (rec,) = test_phase_records(name)
        held = json.dumps([rec["abilities"], rec["triggers"]], sort_keys=True)
        assert json.dumps(_leaders(_of(kind)), sort_keys=True) in held


@pytest.mark.parametrize(
    ("name", "kind"),
    [("Thoughtbound Primoc", {"Subtype": "Wizard"}), ("Wild Mammoth", "Creature")],
)
def test_one_player_alone_has_the_most(name, kind):
    """Phase parks the second half and keeps the "if" nowhere: one player is ahead where
    exactly one attains the most, as it writes "more life than each other player"
    (Ghazban Ogre), and that player gains control."""
    ((_before, after),) = _changed(name)
    alone = {"type": "PlayerCount", "filter": _leaders(_of(kind))}
    asked = {"type": "QuantityComparison", **_count(alone, "EQ", 1)}
    assert after["condition"] == asked
    given = after["execute"]["effect"]
    assert (given["type"], given["target"]) == ("GiveControl", SELF)
    whom = {"type": "PlayerMatching", "player": _leaders(_of(kind))}
    assert given["recipient"] == whom


@pytest.mark.parametrize("name", ["Greener Pastures", "Rivalry"])
def test_that_player_is_the_one_ahead(name):
    """The most of all players counts that player too: it has as many, and alone."""
    ((_before, after),) = _changed(name)
    asked = after["condition"]
    assert asked["type"] == "And"
    has_it, alone = asked["conditions"]
    theirs = _of("Land", controller="ScopedPlayer")
    assert has_it["lhs"]["qty"] == {"type": "ObjectCount", "filter": theirs}
    assert (has_it["comparator"], has_it["rhs"]) == (
        "GE",
        _leaders(_of("Land"))["count"],
    )
    leaders = {"type": "PlayerCount", "filter": _leaders(_of("Land"))}
    assert alone["lhs"]["qty"] == leaders
    effect = after["execute"]["effect"]
    whom = effect["target"] if name == "Rivalry" else effect["owner"]
    assert whom == {"type": "ScopedPlayer"}


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("a player controls more lands than each other player", True),
        ("you control more artifacts than each other player", True),
        ("that player controls more Goblins than each other player", True),
        # one word away
        ("an opponent controls more lands than each other player", False),
        ("a player controls more lands than each opponent", False),
        ("a player controls more lands than you", False),
        ("a player controls as many lands as each other player", False),
        ("a player controls the most lands", False),
        ("you don't control more lands than each other player", False),
        ("a player controls more lands and creatures than each other player", False),
        ("a player controls more lands you control than each other player", False),
    ],
)
def test_who_controls_more_than_each_other_player(words, read):
    event = "At the beginning of each player's upkeep"
    asked = _condition_of(event, f"if {words}, {DRAWS}", **UPKEEP)
    assert (asked is not None) == read


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("that player gains control of ~.", True),
        ("the player who controls the most lands gains control of ~.", True),
        ("the player who controls the fewest lands gains control of ~.", False),
        ("the player who controlled the most lands gains control of ~.", False),
        ("the opponent who controls the most lands gains control of ~.", False),
        ("that player gains control of target creature.", False),
    ],
)
def test_who_gains_control(words, read):
    event = "At the beginning of each player's upkeep"
    assert (_triggered(event, words, **UPKEEP) is not None) == read


def test_an_if_phase_keeps_elsewhere_is_not_written_again():
    """The "if" of a sentence whose second half alone is parked is written on the trigger
    only where no node of it holds a condition."""
    (rec,) = test_phase_records("Wild Mammoth")
    trig = rec["triggers"][0]
    held = {"type": "DuringPlayersTurn", "player": {"type": "Controller"}}
    typed = {**rec, "triggers": [{**trig, "condition": held}]}
    assert read_own_words(typed) is typed
    guarded = {**trig["execute"], "condition": {"type": "IsYourTurn"}}
    below = {**rec, "triggers": [{**trig, "execute": guarded}]}
    assert read_own_words(below) is below


# ── You cast it from <a zone> ────────────────────────────────────────────────

FROM_HAND = {"type": "WasCast", "zone": "Hand", "controller": "You", "owner": "You"}


def test_a_spell_cast_from_anywhere_other_than_your_hand():
    assert _new("Alex Wilder, Runaway") == {
        "type": "And",
        "conditions": [{"type": "WasCast"}, {"type": "Not", "condition": FROM_HAND}],
    }


@pytest.mark.parametrize("name", ["Coal Stoker", "Angel of the Dire Hour", "Hypnox"])
def test_a_spell_cast_from_your_hand_as_phase_reads_it(name):
    held = [t["condition"] for r in test_phase_records(name) for t in r["triggers"]]
    assert FROM_HAND in held
    assert _condition_of(
        "When ~ enters", f"if you cast it from your hand, {DRAWS}"
    ) == (FROM_HAND)


@pytest.mark.parametrize(
    "words",
    [
        "you cast it from exile",
        "you cast it",
        "you cast a spell from your hand",
        "you cast it from your hand or your graveyard",
        "you cast it from anywhere other than your graveyard",
        "it was cast from your hand",
        "an opponent cast it from your hand",
    ],
)
def test_where_a_spell_was_cast_from_one_word_away(words):
    assert _condition_of("When ~ enters", f"if {words}, {DRAWS}") is None


def test_a_card_you_own_is_no_opponents_state():
    """Howling Galefang's card in exile is yours, whoever controls nothing there: its
    haste is read as its own, and an opponent's board has no say in it."""
    links = [
        link
        for link in card_boost_links(test_card("Howling Galefang"))
        if link.conditional
    ]
    assert links
    assert not any(
        kind == "opponent_state" for link in links for kind, _n in link.condition_reads
    )


# ── What happened this turn ──────────────────────────────────────────────────


def _this_turn(kind: str, comparator: str, value: int, **about: object) -> dict:
    asked = _count({"type": kind, **about}, comparator, value)
    return {"type": "QuantityComparison", **asked}


def test_what_died_or_was_exiled_this_turn():
    dead = {"from": "Battlefield", "to": "Graveyard", "filter": _of("Creature")}
    none = _this_turn("ZoneChangeCountThisTurn", "EQ", 0, **dead)
    assert _new("Titan Hunter") == none
    # "a card": no token (phase's words for it are ``NonToken``)
    gone = {"to": "Exile", "filter": _of(properties=[{"type": "NonToken"}])}
    exiled = _this_turn("ZoneChangeCountThisTurn", "GE", 1, **gone)
    assert _new("Ennis, Debate Moderator") == exiled
    assert _new("Ashiok, Wicked Manipulator") == exiled
    held = [{"type": "Another"}, {"type": "InZone", "zone": "Battlefield"}]
    human = _of({"Subtype": "Human"}, controller="You", properties=held)
    asked = _new("White Glove Gourmand")
    assert asked["lhs"]["qty"]["filter"] == human


def test_a_land_that_entered_this_turn_beside_a_land_creature():
    lands = {"player": {"type": "Controller"}, "filter": _of("Land")}
    entered = _this_turn("BattlefieldEntriesThisTurn", "GE", 1, **lands)
    either = _new("Earth Rumble Wrestlers")
    assert either["type"] == "Or"
    assert either["conditions"][1] == entered
    assert either["conditions"][0]["filter"]["type_filters"] == ["Land", "Creature"]


def test_a_spell_or_a_land_that_was_not_played():
    theirs = _this_turn("SpellsCast", "EQ", 0, scope="ScopedPlayer")
    assert _new("Impatience") == theirs
    yours = {"player": {"type": "Controller"}}
    assert _new("Mercadian Atlas") == _this_turn(
        "LandsPlayedThisTurn", "EQ", 0, **yours
    )
    asked = _new("Predatory Advantage")["lhs"]["qty"]
    assert asked["filter"] == _of("Creature")


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("a creature died this turn", "ZoneChangeCountThisTurn"),
        ("no permanents left the battlefield this turn", "ZoneChangeCountThisTurn"),
        ("a creature card left your graveyard this turn", "ZoneChangeCountThisTurn"),
        ("two or more cards were put into exile this turn", "ZoneChangeCountThisTurn"),
        ("a land entered under your control this turn", "BattlefieldEntriesThisTurn"),
        ("an opponent cast a blue and/or black spell this turn", "SpellsCast"),
        ("you played two or more lands this turn", "LandsPlayedThisTurn"),
        ("you attacked with a Hero this turn", "AttackedThisTurn"),
        ("you attacked with two or more creatures this turn", "AttackedThisTurn"),
        # one word away
        ("you attacked with a Hero last turn", None),
        ("you attacked with a Hero", None),
        ("you attacked with a Hero this combat", None),
        ("you attacked with a Hero you control this turn", None),
        ("an opponent attacked with a Hero this turn", None),
        ("you attacked with creatures with total power 6 or greater this turn", None),
        ("a creature died last turn", None),
        ("a creature died this turn and last turn", None),
        ("a creature or planeswalker died this turn", None),
        ("a creature you control died this turn", None),
        ("a creature card died this turn", None),
        ("a creature entered this turn", None),
        ("a creature was put into exile this turn", None),
        ("a card was put into exile", None),
        ("a creature card was put into your graveyard this turn", None),
        ("you had another creature enter the battlefield this turn", None),
        ("two or more opponents cast a spell this turn", None),
        ("an opponent cast two or more spells this turn", None),
        ("you cast a blue and black spell this turn", None),
        ("that player cast a spell this turn", None),
        ("you didn't play a card this turn", None),
        ("you didn't play two or more lands this turn", None),
        ("it's the first time counters have been put on it this turn", None),
    ],
)
def test_what_happened_this_turn(words, read):
    asked = _condition_of("When ~ enters", f"if {words}, {DRAWS}")
    assert (asked and asked["lhs"]["qty"]["type"]) == read


def _phases(node: object, kind: str) -> list[dict]:
    """Every node of ``kind`` under ``node``."""
    if isinstance(node, list):
        return [found for held in node for found in _phases(held, kind)]
    if not isinstance(node, dict):
        return []
    own = [node] if node.get("type") == kind else []
    return own + [found for held in node.values() for found in _phases(held, kind)]


@pytest.mark.parametrize(
    ("name", "words"),
    [
        ("Thaumaton Torpedo", "you attacked with a Spacecraft this turn"),
        ("Minas Tirith", "you attacked with two or more creatures this turn"),
        ("Windbrisk Heights", "you attacked with three or more creatures this turn"),
    ],
)
def test_what_you_attacked_with_as_phase_reads_it(name, words):
    (rec,) = test_phase_records(name)
    (theirs,) = _phases(rec, "AttackedThisTurn")
    asked = _condition_of("When ~ enters", f"if {words}, {DRAWS}")
    assert asked["lhs"]["qty"] == theirs


def test_what_you_attacked_with_while_a_static_ability_holds():
    asked = _new("Deepway Navigator")
    assert asked["lhs"]["qty"]["filter"] == _of({"Subtype": "Merfolk"})
    assert (asked["comparator"], asked["rhs"]["value"]) == ("GE", 3)


# ── A static ability's condition that phase left as text ─────────────────────

GETS = "~ gets +2/+2"
WHILE_EQUIPPED = "~ is equipped"


def test_a_condition_left_as_text_is_typed_where_all_of_it_is_read():
    rec = _static(f"As long as {WHILE_EQUIPPED}, {GETS}.", WHILE_EQUIPPED)
    assert type_unread_conditions(rec)
    assert rec["static_abilities"][0]["condition"] == {"type": "SourceIsEquipped"}


def test_an_unless_phase_denies_stays_denied():
    words = f"{GETS} unless {WHILE_EQUIPPED}."
    rec = _static(words, WHILE_EQUIPPED, type="Not")
    assert type_unread_conditions(rec)
    assert rec["static_abilities"][0]["condition"] == {
        "type": "Not",
        "condition": {"type": "SourceIsEquipped"},
    }


@pytest.mark.parametrize(
    ("words", "text", "condition"),
    [
        # phase cut the condition short: words are left behind it
        (f"As long as {WHILE_EQUIPPED} by a Sword, {GETS}.", WHILE_EQUIPPED, {}),
        # the word in front turns it, and phase's node does not
        (f"{GETS} unless {WHILE_EQUIPPED}.", WHILE_EQUIPPED, {}),
        (f"{GETS} as long as {WHILE_EQUIPPED}.", WHILE_EQUIPPED, {"type": "Not"}),
        # a word of the condition itself is left
        (f"As long as {WHILE_EQUIPPED} twice, {GETS}.", f"{WHILE_EQUIPPED} twice", {}),
        # a static ability names nothing "it" could stand for
        (f"As long as it's equipped, {GETS}.", "it's equipped", {}),
    ],
)
def test_a_condition_left_as_text_stays_where_a_word_is_left(words, text, condition):
    rec = _static(words, text, **condition)
    before = json.dumps(rec)
    assert not type_unread_conditions(rec)
    assert json.dumps(rec) == before


# ── The three groups of rules joined, and what a condition may name ─────────


def _bearer(kind: str, *, of: str = "Permanent") -> dict:
    held = {**_attached("Aura"), "type_filters": [of, kind]}
    return {"type": "ControlsType", "filter": held}


def test_what_this_card_enchants_is_of_either_kind():
    said = "if enchanted permanent is a creature or land, tap it."
    read = _triggered("When ~ enters", said)
    assert read is not None
    held = read["condition"]
    assert held["type"] == "Or"
    assert [one["type"] for one in held["conditions"]] == ["ControlsType"] * 2
    kinds = [one["filter"]["type_filters"] for one in held["conditions"]]
    assert kinds == [["Permanent", "Creature"], ["Permanent", "Land"]]
    both = "if enchanted permanent is a creature and land, tap it."
    assert _triggered("When ~ enters", both) is None


def test_that_player_is_the_one_chosen_with_the_number_phase_gives():
    words = (
        "Target player discards a card. If that player controls a Swamp, draw a card."
    )
    held = {**_parked(words), "description": words, "cost": None}
    first = read_own_words({"abilities": [held]})["abilities"][0]
    draws = first["sub_ability"]
    assert draws["effect"]["type"] == "Draw"
    whose = [node["controller"] for node in _typed_nodes(draws["condition"])]
    assert whose == [{"DeclaredPlayer": {"group": first["declares_chosen_group"]}}]


def _typed_nodes(node: object) -> list[dict]:
    if isinstance(node, list):
        return [one for held in node for one in _typed_nodes(held)]
    if not isinstance(node, dict):
        return []
    here = [node] if node.get("type") == "Typed" else []
    return here + _typed_nodes([*node.values()])


SOLDIERS = "Create X 1/1 white Soldier creature tokens"


@pytest.mark.parametrize(
    ("front", "read"),
    [
        (f"{SOLDIERS}.", True),
        # the words say what X is, so it is not what was paid
        (f"{SOLDIERS}, where X is the number of lands you control.", False),
    ],
)
def test_x_is_what_was_paid_only_where_the_words_tell_no_other(front, read):
    last = "If X is 6 or more, draw a card."
    first = {**_parked(front), "description": f"{front} {last}"}
    first["effect"] = {"type": "Token", "name": "Soldier"}
    first["sub_ability"] = {**_parked(last), "sub_link": "SequentialSibling"}
    made = read_own_words({"abilities": [first]})["abilities"][0]["sub_ability"]
    assert (made["effect"]["type"] == "Draw") == read


# invariant: rules-1 read it so already, and no test held it
def test_sarevok_asks_of_every_permanent_and_loses_as_much_as_its_power():
    ((_before, after),) = _changed("Sarevok, Deathbringer")
    asked = json.dumps(after["condition"])
    assert "ZoneChangeCountThisTurn" in asked
    assert '"You"' not in asked  # "if no permanents left the battlefield"
    assert '"value": 0' in asked
    lost = after["execute"]["effect"]
    assert lost["type"] == "LoseLife"
    assert lost["amount"]["qty"] == {"type": "Power", "scope": {"type": "Source"}}


# ── What phase reads itself one day ──────────────────────────────────────────


# invariant: a canary on phase's own record
@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    "name",
    [
        "Warchanter Skald",
        "Trail of Mystery",
        "Kosei, Penitent Warlord",
        "Spiritual Sanctuary",
        "Windwright Mage",
        "Howling Galefang",
        "Homarid",
        "Tidal Influence",
        "Darigaaz Reincarnated",
        "Greener Pastures",
        "Rivalry",
        "Thoughtbound Primoc",
        "Wild Mammoth",
        "Alex Wilder, Runaway",
        "Titan Hunter",
        "Impatience",
        "Mercadian Atlas",
        "Dog Umbra",
        "Deepway Navigator",
    ],
)
def test_a_condition_phase_leaves_canary(name):
    """Fails once phase types the condition itself: close its line in
    ``impact/rules-1/for-phase.md`` and look at the arm again."""
    said = json.dumps([before for before, _after in _changed(name)])
    assert "Unimplemented" in said or "Unrecognized" in said
