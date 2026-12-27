"""Sentences of much played limited cards that phase parks, or of which it drops a part
(``_card_ir/oracle``): what our grammar writes for them, each beside phase's own form for
the same words, and the near sentences it leaves."""

import json
from dataclasses import replace

import pytest

from mtg_utils._card_ir.oracle import read_own_words
from mtg_utils._card_ir.oracle.context import Named, ParseContext
from mtg_utils._card_ir.oracle.oracle_condition import condition
from mtg_utils._card_ir.oracle.oracle_cost import EQUIP, LESS_FOR_SOME
from mtg_utils._card_ir.oracle.oracle_effect.imperative import put_counters_on_one
from mtg_utils._card_ir.oracle.walk import links
from mtg_utils.testkit import test_phase_records

PARENT = {"type": "ParentTarget"}
YOU = {"type": "Controller"}


def _of(kinds: list, *properties: dict, controller: str | None = None) -> dict:
    held = {"controller": controller, "properties": list(properties)}
    return {"type": "Typed", "type_filters": kinds, **held}


def _records(name: str) -> tuple[dict, dict]:
    """The face ``name`` as phase has it, and as we do."""
    (rec,) = (rec for rec in test_phase_records(name) if rec["name"] == name)
    return rec, read_own_words(rec)


def _said(rec: dict, was: str, now: str) -> dict:
    """``rec`` with other words printed and phase's nodes left as they stand."""
    text = json.dumps(rec, ensure_ascii=False)
    assert was in text
    return json.loads(text.replace(was, now))


def _bodies(rec: dict, n: int = 0) -> list[dict]:
    """The chain of the ``n``-th ability, or of the last trigger of a permanent."""
    held = rec["abilities"][n] if rec.get("abilities") else rec["triggers"][-1]
    return [*links(held.get("execute") or held)]


def _but(node: object, field: str) -> object:
    """``node`` with every ``field`` left out, to compare the rest."""
    if isinstance(node, dict):
        return {k: _but(v, field) for k, v in node.items() if k != field}
    return [_but(v, field) for v in node] if isinstance(node, list) else node


# ── An "if" of which phase kept nothing (its request #12820 has six of them) ──


def _at_least(qty: dict, many: int) -> dict:
    left = {"type": "Ref", "qty": qty}
    asks = {"comparator": "GE", "rhs": {"type": "Fixed", "value": many}}
    return {"type": "QuantityCheck", "lhs": left, **asks}


POWER_FOUR = {
    "type": "PtComparison",
    "stat": "Power",
    "scope": "Current",
    "comparator": "GE",
    "value": {"type": "Fixed", "value": 4},
}
HERE = {"type": "InZone", "zone": "Battlefield"}
A_BIG_ONE = _of(["Creature"], POWER_FOUR, HERE, controller="You")
COLORLESS = {"type": "ColorCount", "comparator": "EQ", "count": 0}
OF_ITS_NAME = (
    {"type": "SameNameAsParentTarget"},
    {"type": "DistinctFrom", "reference": PARENT},
)
IN_YOUR_YARD = {
    "type": "ZoneCardCount",
    "zone": "Graveyard",
    "card_types": [],
    "scope": "Controller",
    "filter": _of(["Creature"], COLORLESS),
}
#: Which body the "if" is of, and what it asks, in the form phase's request writes.
ASKED = {
    "Wild Slash": (0, _at_least({"type": "ObjectCount", "filter": A_BIG_ONE}, 1)),
    "Delve too Deep": (1, _at_least({"type": "CostXPaid"}, 7)),
    "Grizzled Angler": (1, _at_least(IN_YOUR_YARD, 1)),
    "Winnow": (
        0,
        _at_least(
            {"type": "ObjectCount", "filter": _of(["Permanent"], *OF_ITS_NAME)}, 1
        ),
    ),
    "Enshrouding Mist": (
        2,
        {
            "type": "TargetMatchesFilter",
            "filter": _of([], {"type": "Renowned"}),
            "use_lki": False,
        },
    ),
    "Henry Wu, InGen Geneticist": (
        1,
        {
            "type": "TargetMatchesFilter",
            "filter": _of([], {**POWER_FOUR, "value": {"type": "Fixed", "value": 3}}),
            "use_lki": True,
            "subject": {"type": "EventTarget"},
        },
    ),
}


@pytest.mark.parametrize("name", ASKED)
def test_an_if_phase_dropped_is_asked(name):
    before, after = _records(name)
    at, asked = ASKED[name]
    assert _bodies(before)[at]["condition"] is None
    assert _bodies(after)[at]["condition"] == asked
    assert _but(before, "condition") == _but(after, "condition")


def test_an_if_phase_dropped_from_a_mode_is_asked():
    """Concord with the Kami: "draw a card if you control an enchanted creature"."""
    before, after = _records("Concord with the Kami")
    modes = _bodies(before)[0]["mode_abilities"], _bodies(after)[0]["mode_abilities"]
    assert [mode["condition"] for mode in modes[0]] == [None] * 3
    held = {"Draw": "Aura", "Token": "Equipment"}
    for body in modes[1][1:]:
        worn = {"type": "HasAttachment", "kind": held[body["effect"]["type"]]}
        one = _of(["Creature"], worn, HERE, controller="You")
        assert body["condition"] == _at_least({"type": "ObjectCount", "filter": one}, 1)
    assert modes[1][0] == modes[0][0]


@pytest.mark.parametrize(
    ("name", "was", "now"),
    [
        ("Wild Slash", "If you control", "Unless you control"),
        ("Wild Slash", "power 4 or greater", "power 4 or greater other than ~"),
        ("Wild Slash", "can't be prevented this turn", "can't be prevented"),
        ("Wild Slash", "Wild Slash deals 2", "Draw a card.\\nWild Slash deals 2"),
        ("Delve too Deep", "X was 7 or greater", "X was 7 or 8"),
        ("Delve too Deep", "X was 7 or greater", "X wasn't 7 or greater"),
        ("Grizzled Angler", "there is a colorless", "there is a colorless or red"),
        ("Grizzled Angler", "in your graveyard, transform", "there, transform"),
        ("Winnow", "if another permanent", "if a permanent"),
        ("Winnow", "the same name is on", "the same name was on"),
        ("Winnow", "another permanent with", "another tapped permanent with"),
        ("Winnow", "another permanent with", "another permanent you control with"),
        ("Enshrouding Mist", "it's renowned", "it's renowned or tapped and red"),
        ("Henry Wu, InGen Geneticist", "exploited creature had", "exploited card had"),
    ],
)
def test_an_if_one_word_away_is_left(name, was, now):
    before, _after = _records(name)
    near = _said(before, was, now)
    assert read_own_words(near) == near


def test_the_exploited_creature_is_named_by_that_event_alone():
    before, after = _records("Henry Wu, InGen Geneticist")
    other = json.loads(json.dumps(before).replace('"Exploited"', '"Attacks"'))
    assert before != after
    assert read_own_words(other) == other


# ── A second printed line that replaces the first one's damage (CR 614.15) ───


@pytest.mark.parametrize(
    ("name", "more", "asked"),
    [
        ("Arrow Storm", 5, {"type": "AttackedThisTurn", "scope": "Controller"}),
        ("Lightning Surge", 6, {"type": "GraveyardSize", "player": YOU}),
    ],
)
def test_a_line_that_deals_more_damage_instead(name, more, asked):
    """As phase has it for Urza's Rage, which says it all in one line."""
    before, after = _records(name)
    first, again, unprevented = _bodies(after)
    assert first == {**_bodies(before)[0], "sub_ability": first["sub_ability"]}
    assert again["effect"]["amount"] == {"type": "Fixed", "value": more}
    assert again["effect"]["target"] == PARENT
    assert again["condition"] == _bodies(before)[1]["condition"]
    assert again["condition"]["type"] == "ConditionInstead"
    assert again["condition"]["inner"]["lhs"]["qty"] == asked
    assert "declares_chosen_group" not in again
    (rage,) = test_phase_records("Urza's Rage")
    said = [body["effect"] for body in _bodies(rage)[1:]]
    assert unprevented["effect"] == said[1]
    assert {**again["effect"], "amount": None} == {**said[0], "amount": None}


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("and the damage can't be prevented", "and damage can't be prevented"),
        ("and the damage can't", "and the damage to creatures can't"),
        ("to that permanent or player", "to that creature"),
        ("If you attacked this turn", "Unless you attacked this turn"),
        ("If you attacked this turn", "If you attacked last turn"),
        ("Raid — If", "Raid — Draw a card. If"),
    ],
)
def test_a_line_near_the_one_that_deals_more_is_left(was, now):
    before, _after = _records("Arrow Storm")
    near = _said(before, was, now)
    assert read_own_words(near) == near


# ── A static ability phase read no more of than its "as long as" ─────────────


ENCHANTED = _of(["Creature"], {"type": "EnchantedBy"})


def _asking(rec: dict) -> dict:
    """The one static ability of ``rec`` that asks something."""
    (found,) = [held for held in rec["static_abilities"] if held["condition"]]
    return found


@pytest.mark.parametrize(
    ("name", "mode", "affected"),
    [
        ("Unable to Scream", "CantBeTurnedFaceUp", ENCHANTED),
        ("Seton's Desire", {"MustBeBlockedByAll": {}}, ENCHANTED),
        ("Stone-Tongue Basilisk", {"MustBeBlockedByAll": {}}, {"type": "SelfRef"}),
    ],
)
def test_a_static_that_only_asked_does_something(name, mode, affected):
    before, after = _records(name)
    was, now = _asking(before), _asking(after)
    assert (was["mode"], was["modifications"]) == ("Continuous", [])
    assert now["condition"] == was["condition"]
    assert now["description"] == was["description"]
    assert (now["mode"], now["affected"]) == (mode, affected)
    others = [held for held in before["static_abilities"] if held is not was]
    assert [held for held in after["static_abilities"] if held is not now] == others


def test_the_forms_are_those_phase_writes_for_the_line_alone():
    """Karlov Watchdog's "can't be turned face up", and Lure's "do so"."""
    (watchdog,) = test_phase_records("Karlov Watchdog")
    modes = [held["mode"] for held in watchdog["static_abilities"]]
    _before, scream = _records("Unable to Scream")
    assert _asking(scream)["mode"] in modes
    (lure,) = test_phase_records("Lure")
    _before, desire = _records("Seton's Desire")
    ours, (theirs,) = _asking(desire), lure["static_abilities"]
    said = ("condition", "description")
    assert {**ours, **dict.fromkeys(said)} == {**theirs, **dict.fromkeys(said)}


@pytest.mark.parametrize(
    ("name", "was", "now"),
    [
        ("Unable to Scream", "can't be turned face up", "can't be turned face down"),
        ("Unable to Scream", "it can't", "its controller can't"),
        ("Unable to Scream", "is face down", "is tapped"),
        ("Seton's Desire", "all creatures able", "two creatures able"),
        ("Seton's Desire", "do so", "do so this turn"),
        ("Stone-Tongue Basilisk", "seven or more", "eight or more"),
    ],
)
def test_a_static_one_word_away_is_left(name, was, now):
    """The last two of the first card and the last: phase's own condition is another
    than the words, and none is chosen."""
    before, _after = _records(name)
    near = _said(before, was, now)
    assert read_own_words(near) == near


@pytest.mark.parametrize("name", ["Wardscale Dragon", "Hungering Yeti"])
def test_a_static_that_does_what_has_no_rule_is_left(name):
    before, after = _records(name)
    assert _asking(after) == _asking(before)


# ── Cards exiled to be played, put away where they were not ──────────────────


def _parked_as(rec: dict, name: str) -> tuple[dict, dict]:
    """The body phase parks under ``name`` and the one in front of it."""
    chain = _bodies(rec)
    (at,) = [n for n, held in enumerate(chain) if held["effect"].get("name") == name]
    return chain[at], chain[at - 1]


SWEEP = "delayed_unplayed_exile_sweep"


@pytest.mark.parametrize(
    ("name", "when"),
    [
        ("Glimpse the Impossible", {"type": "AtNextPhase", "phase": "End"}),
        (
            "Grinning Totem",
            {"type": "AtNextPhaseForPlayer", "phase": "Upkeep", "player": 0},
        ),
    ],
)
def test_what_was_not_played_is_put_away_later(name, when):
    """The set the cards may be played from is the set that is put away, in the form
    phase has for exiled cards that come back at the next end step."""
    before, after = _records(name)
    was, played = _parked_as(before, SWEEP)
    chain = _bodies(after)
    assert not [held for held in chain if held["effect"]["type"] == "Unimplemented"]
    (later,) = [h for h in chain if h["effect"]["type"] == "CreateDelayedTrigger"]
    assert later["effect"]["condition"] == when
    assert later["effect"]["uses_tracked_set"] is True
    assert later["sub_link"] == was["sub_link"]
    moved = later["effect"]["effect"]["effect"]
    assert (moved["type"], moved["origin"], moved["destination"]) == (
        "ChangeZone",
        "Exile",
        "Graveyard",
    )
    assert moved["target"] == played["effect"]["target"]
    assert moved["target"]["type"] == "TrackedSet"


def test_what_is_said_of_the_tokens_is_done_when_they_are_made():
    """Glimpse the Impossible: phase left "Those tokens have ..." in the spell itself,
    where the set in hand is the cards it exiled. Behind the tokens it is phase's own
    form of that sentence, Vile Redeemer's."""
    before, after = _records("Glimpse the Impossible")
    given = _bodies(before)[-1]
    assert given["effect"]["type"] == "GenericEffect"
    later = _bodies(after)[-1]
    _put, made, theirs = links(later["effect"]["effect"])
    assert made["effect"]["count"]["qty"] == {
        "type": "FilteredTrackedSetSize",
        "filter": _of(["Card"]),
        "destination": "Graveyard",
    }
    assert (made["effect"]["name"], made["effect"]["colors"]) == ("Eldrazi Spawn", [])
    (redeemer,) = test_phase_records("Vile Redeemer")
    of_them = _bodies(redeemer)[-1]["effect"]
    ((own,), (now,)) = (e["static_abilities"] for e in (of_them, theirs["effect"]))
    (had,) = given["effect"]["static_abilities"]
    assert had["affected"]["type"] == "TrackedSet"
    assert now == {**had, "affected": own["affected"]}
    assert {**theirs["effect"], "static_abilities": [own]} == of_them
    assert {**theirs, "effect": given["effect"]} == given
    (starcage,) = test_phase_records("Pinnacle Starcage")
    counts = [
        held["effect"]["count"]
        for ability in starcage["abilities"]
        for held in links(ability)
        if held["effect"]["type"] == "Token"
    ]
    assert made["effect"]["count"] in counts


@pytest.mark.parametrize(
    ("name", "was", "now"),
    [
        ("Glimpse the Impossible", "remain exiled", "were played"),
        ("Glimpse the Impossible", "next end step", "next combat"),
        ("Glimpse the Impossible", "into your graveyard, then", "into your hand, then"),
        # a token that would be made with no card left
        (
            "Glimpse the Impossible",
            " for each card put into your graveyard this way",
            "",
        ),
        ("Glimpse the Impossible", "for each card put", "for each red card put"),
        ("Grinning Totem", "you haven't played it", "an opponent played it"),
        ("Grinning Totem", "its owner's graveyard", "its owner's library"),
        # nothing done with the card itself
        ("Grinning Totem", "put it into its owner's graveyard", "draw a card"),
        ("Glimpse the Impossible", "this way.", "this way if you control a creature."),
    ],
)
def test_a_sweep_one_word_away_is_left(name, was, now):
    before, _after = _records(name)
    near = _said(before, was, now)
    assert _parked_as(read_own_words(near), SWEEP) == _parked_as(near, SWEEP)


def test_cards_that_go_back_to_their_owners_are_left():
    """Mnemonic Betrayal: "return them to their owners' graveyards", which phase has as
    a card moved from a graveyard; no part of it is parked."""
    (rec,) = test_phase_records("Mnemonic Betrayal")
    assert read_own_words(rec) == rec


def test_a_card_that_makes_a_token_whenever_the_other_is_left():
    """Bank Job: "if that card is still exiled, put it into your graveyard and create a
    Treasure token": the Treasure is under the "if" too, for which no record shows a
    form."""
    before, after = _records("Bank Job")
    assert _parked_as(after, SWEEP) == _parked_as(before, SWEEP)


# ── A part of a cost left as words ───────────────────────────────────────────


def _cost(rec: dict) -> list[dict]:
    """The parts of the one cost of several of ``rec``."""
    costs = [ability["cost"] for ability in rec["abilities"] if ability.get("cost")]
    (held,) = [cost for cost in costs if cost["type"] == "Composite"]
    return held["costs"]


def test_a_card_and_two_others_of_its_name_are_exiled_from_the_graveyard():
    """Say Its Name: phase split the list at its "and", and knew no zone for the first
    part and nothing of the second."""
    before, after = _records("Say Its Name")
    assert _cost(before)[1]["type"] == "Unimplemented"
    itself, others = _cost(after)
    named = {"type": "Named", "name": "say its name"}
    there = {"type": "InZone", "zone": "Graveyard"}
    whom = _of(["Card"], {"type": "Another"}, there, named, controller="You")
    assert itself == {**_cost(before)[0], "zone": "Graveyard"}
    assert others == {"type": "Exile", "count": 2, "zone": "Graveyard", "filter": whom}


def _nodes(node: object, kind: str) -> list[dict]:
    """Every node of ``kind`` under ``node``."""
    held = list(node.values()) if isinstance(node, dict) else node
    if not isinstance(held, list):
        return []
    itself = [node] if isinstance(node, dict) and node.get("type") == kind else []
    return itself + [found for under in held for found in _nodes(under, kind)]


def test_the_two_parts_are_those_phase_writes_apart():
    """Mother Bear is exiled from the graveyard, Sentinel's Eyes escapes with two other
    cards, and Tarox Bladewing asks for a card of its name."""
    _before, after = _records("Say Its Name")
    itself, others = _cost(after)
    assert itself in _nodes(test_phase_records("Mother Bear"), "Exile")
    *theirs, named = others["filter"]["properties"]
    unnamed = {**others, "filter": {**others["filter"], "properties": theirs}}
    assert unnamed in _nodes(test_phase_records("Sentinel's Eyes"), "Exile")
    (name,) = _nodes(test_phase_records("Tarox Bladewing"), "Named")
    assert {**named, "name": "tarox bladewing"} == name


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("two other cards named", "two other creature cards named"),
        ("two other cards", "X other cards"),
        ("from your graveyard: Search", "from your hand: Search"),
        ("from your graveyard: Search", "from your graveyard, Pay 2 life: Search"),
    ],
)
def test_a_cost_near_it_is_left(was, now):
    before, _after = _records("Say Its Name")
    near = _said(before, was, now)
    assert _cost(read_own_words(near)) == _cost(near)


# ── Two subjects and one "until end of turn" ─────────────────────────────────

YOURS = _of(["Creature"], controller="You")


def _sized(kind: str, power: int, toughness: int, whom: dict) -> dict:
    sides = {
        side: {"type": "Fixed", "value": size}
        for side, size in (("power", power), ("toughness", toughness))
    }
    return {"type": kind, **sides, "target": whom}


def _pair(rec: dict) -> tuple[dict, dict]:
    """The two bodies that change something for a while."""
    kinds = ("Pump", "PumpAll", "GenericEffect")
    held = [body for body in _bodies(rec) if body["effect"]["type"] in kinds]
    (one, other) = held
    return one, other


@pytest.mark.parametrize(
    ("name", "one", "keyword"),
    [
        ("Wargling", _sized("Pump", 1, 0, {"type": "SelfRef"}), "Trample"),
        (
            "Moku, Meandering Drummer",
            _sized("Pump", 2, 1, {"type": "SelfRef"}),
            "Haste",
        ),
    ],
)
def test_what_the_others_gain_is_not_on_the_card_itself(name, one, keyword):
    before, after = _records(name)
    (folded,) = [b for b in _bodies(before) if b["effect"]["type"] == "GenericEffect"]
    (static,) = folded["effect"]["static_abilities"]
    given = {"type": "AddKeyword", "keyword": keyword}
    assert (static["affected"], given in static["modifications"]) == (
        {"type": "SelfRef"},
        True,
    )
    first, second = _pair(after)
    assert first == {**folded, "effect": one, "sub_ability": first["sub_ability"]}
    (static,) = second["effect"]["static_abilities"]
    assert (static["affected"], static["modifications"]) == (YOURS, [given])
    assert first["duration"] == second["duration"] == "UntilEndOfTurn"


@pytest.mark.parametrize(
    ("name", "other"),
    [
        (
            "Zealous Persecution",
            _sized("PumpAll", -1, -1, _of(["Creature"], controller="Opponent")),
        ),
        (
            "Sigil Blessing",
            _sized(
                "PumpAll",
                1,
                1,
                _of(
                    ["Creature"],
                    {"type": "DistinctFrom", "reference": PARENT},
                    controller="You",
                ),
            ),
        ),
    ],
)
def test_the_second_subject_phase_lost_is_there(name, other):
    before, after = _records(name)
    (alone,) = _bodies(before)
    first, second = _pair(after)
    assert first == {**alone, "sub_ability": second}
    assert second["effect"] == other


def test_two_bodies_are_what_phase_writes_for_two_targets():
    """Skulduggery: phase has both, and its record stays."""
    before, after = _records("Skulduggery")
    assert after == before
    assert len(_pair(before)) == 2


@pytest.mark.parametrize(
    ("name", "was", "now"),
    [
        # what phase holds is not the first of the two, nor both together
        ("Wargling", "gets +1/+0", "gets +2/+0"),
        ("Wargling", "gain trample", "gain haste"),
        ("Zealous Persecution", "get +1/+1 and", "get +1/+2 and"),
        # another reading of the second half
        ("Sigil Blessing", "other creatures", "some other creatures"),
        ("Zealous Persecution", "get -1/-1", "get -1/-1 and attack"),
        # a duration of its own for each half
        (
            "Moku, Meandering Drummer",
            "and creatures you control gain haste until",
            "until end of turn, then creatures you control gain haste until",
        ),
    ],
)
def test_two_halves_near_them_are_left(name, was, now):
    before, _after = _records(name)
    near = _said(before, was, now)
    assert read_own_words(near) == near


# ── Two cards a search found, one here and the other there ───────────────────


def test_the_other_card_found_goes_to_the_hand():
    """Flourishing Bloom-Kin: phase put both Forests onto the battlefield. Cultivate
    says the same in one sentence, and there phase has the two places."""
    before, after = _records("Flourishing Bloom-Kin")
    search, _one, _other, shuffle = _bodies(before)
    found, shuffled = _bodies(after)
    (cultivate,) = test_phase_records("Cultivate")
    split = _bodies(cultivate)[0]["effect"]["split"]
    assert found["effect"] == {**search["effect"], "split": split}
    assert split["rest_destination"] == "Hand"
    assert shuffled == shuffle


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("up to two Forest", "up to three Forest"),
        ("the other into your hand", "the other into your library"),
        ("Put one of them", "Put one of them you like"),
        ("onto the battlefield tapped", "onto the battlefield"),
        (", then shuffle", ""),
    ],
)
def test_two_cards_found_and_put_otherwise_are_left(was, now):
    before, _after = _records("Flourishing Bloom-Kin")
    near = _said(before, was, now)
    if "three" in now:
        search = _bodies(near)[0]["effect"]
        search["count"] = {"type": "UpTo", "max": {"type": "Fixed", "value": 3}}
    assert read_own_words(near) == near


def test_two_moves_of_one_sentence_are_left():
    """Phase puts the cards twice, once for each sentence: two moves of one sentence
    are some other reading of it."""
    before, _after = _records("Flourishing Bloom-Kin")
    _bodies(before)[2]["sub_link"] = None
    assert read_own_words(before) == before


# ── The first time in each of your turns, of a trigger left as words ─────────


def test_the_first_life_of_each_of_your_turns():
    """Cat Collector: phase kept the whole line as words. Attended Healer says "each
    turn", and phase has it as an ability that triggers once a turn; whose turn it is
    stands beside, as for "during your turn"."""
    before, after = _records("Cat Collector")
    food, cat = after["triggers"]
    assert food == before["triggers"][0]
    (healer,) = test_phase_records("Attended Healer")
    theirs = healer["triggers"][0]
    turn = {"type": "DuringPlayersTurn", "player": {"type": "Controller"}}
    words = before["triggers"][1]["description"]
    assert cat["condition"] == turn
    assert cat["execute"]["effect"] == theirs["execute"]["effect"]
    apart = dict.fromkeys(("condition", "execute", "description"))
    assert {**cat, **apart} == {**theirs, **apart}
    assert cat["description"] == words


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("you gain life for", "an opponent gains life for"),
        ("first time", "second time"),
        ("each of your turns", "each of their turns"),
        ("create a 1/1 white Cat creature token", "adopt a cat"),
        (", create a 1/1", ", if you control a Cat, create a 1/1"),
    ],
)
def test_a_first_time_near_it_is_left(was, now):
    before, _after = _records("Cat Collector")
    near = _said(before, was, now)
    assert read_own_words(near) == near


@pytest.mark.parametrize(
    ("field", "held"),
    [
        ("condition", {"type": "IsRingBearer"}),
        ("constraint", {"type": "OncePerGame"}),
    ],
)
def test_a_trigger_phase_asks_something_of_is_left(field, held):
    """One of the two is wrong, and nothing tells which."""
    before, _after = _records("Cat Collector")
    before["triggers"][1][field] = held
    assert read_own_words(before) == before


# ── A counter on one of several targets ──────────────────────────────────────


def test_one_of_the_tapped_creatures_gets_the_counter():
    """Aerith Rescue Mission, in the form phase has for Cannibalize ("Exile one of those
    creatures"): one of the targets is chosen, and that one gets it."""
    before, after = _records("Aerith Rescue Mission")
    tap, put = _bodies(before, 1)
    same, chosen, counter = _bodies(after, 1)
    (cannibalize,) = test_phase_records("Cannibalize")
    assert chosen["effect"] == _bodies(cannibalize)[1]["effect"]
    assert _but(same, "sub_ability") == _but(tap, "sub_ability")
    assert (counter["effect"], chosen["sub_link"]) == (put["effect"], put["sub_link"])
    assert after["abilities"][0] == before["abilities"][0]


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("on one of them", "on each of them"),
        ("on one of them", "on one of them at random"),
        ("up to three target creatures", "target creature"),
    ],
)
def test_a_counter_on_others_of_them_is_left(was, now):
    before, _after = _records("Aerith Rescue Mission")
    near = _said(before, was, now)
    if now == "target creature":
        near["abilities"][1]["multi_target"] = None
    assert read_own_words(near) == near


def test_the_one_of_them_is_a_permanent():
    """The choice is of the battlefield's: of three target cards none is there."""
    said = "put a stun counter on one of them"
    for kinds, read in ((("creature",), True), (("card", "creature"), False)):
        told = ParseContext(several=Named(PARENT, frozenset(kinds)))
        assert (put_counters_on_one(told).run(said) is not None) == read


def test_another_counter_than_phase_put_is_left():
    before, _after = _records("Aerith Rescue Mission")
    held = json.dumps(before["abilities"][1])
    before["abilities"][1] = json.loads(held.replace('"stun"', '"P1P1"'))
    assert read_own_words(before) == before


def test_a_second_one_of_them_is_left():
    """Wicked Slumber: "Then put a stun counter on either of them": phase's choice is
    of what the instruction before handed on, which then is the one just chosen."""
    before, after = _records("Wicked Slumber")
    assert after == before


# ── Counters that would be put, and more of them put instead ─────────────────


def test_more_counters_are_put_until_end_of_turn():
    """Prairie Dog: the replacement phase has for the line of Hardened Scales, of what
    you put yourself as in Vorinclex, Monstrous Raider, there for the turn as phase has
    the one of Mistcaller."""
    before, after = _records("Prairie Dog")
    (was,), (now,) = _bodies(before), _bodies(after)
    (scales,) = test_phase_records("Hardened Scales")
    (raider,) = test_phase_records("Vorinclex, Monstrous Raider")
    (mistcaller,) = test_phase_records("Mistcaller")
    line, ours = scales["replacements"][0], now["effect"]["replacement"]
    beside = {f: raider["replacements"][0][f] for f in YOURS_TO_PUT}
    assert {**line, **beside, "description": None} == ours
    theirs = _bodies(mistcaller)[0]
    for field in ("type", "target"):
        assert now["effect"][field] == theirs["effect"][field]
    assert now["duration"] == theirs["duration"] == was["duration"]
    assert _but(now, "effect") == _but(was, "effect")


YOURS_TO_PUT = ("valid_player", "counter_replacement_subject")


def test_counters_of_any_kind_and_twice_as_many():
    """Brad Boimler: "one or more counters", of any kind, as of Winding Constrictor; Lt.
    Cmdr. Geordi La Forge: a line of the card itself, "twice that many" as in Branching
    Evolution."""
    _before, brad = _records("Brad Boimler, Eager Ensign")
    (constrictor,) = test_phase_records("Winding Constrictor")
    ours = _bodies(brad)[0]["effect"]["replacement"]
    line = constrictor["replacements"][0]
    apart = {"valid_card": _of(["Permanent"], controller="You"), "description": None}
    assert ours == {**line, **apart}
    before, geordi = _records("Lt. Cmdr. Geordi La Forge")
    (evolution,) = test_phase_records("Branching Evolution")
    (ours,), line = geordi["replacements"], evolution["replacements"][0]
    assert (geordi["abilities"], len(before["abilities"])) == ([], 1)
    assert ours["quantity_modification"] == line["quantity_modification"]
    assert ours["counter_match"] == {"type": "OfType", "data": "charge"}
    assert ours["valid_card"] == _of(["Artifact"], controller="You")
    assert (ours["valid_player"], ours["event"]) == ("You", "AddCounter")


@pytest.mark.parametrize(
    ("name", "was", "now"),
    [
        ("Prairie Dog", "that many plus one", "that many minus one"),
        ("Prairie Dog", "on it instead", "on another creature instead"),
        ("Prairie Dog", "+1/+1 counters on it instead", "-1/-1 counters on it instead"),
        ("Prairie Dog", "if you would put", "if you would remove"),
        ("Prairie Dog", "on a creature you control, put", "on two creatures, put"),
        ("Brad Boimler, Eager Ensign", "those kinds of", "the other kinds of"),
        ("Lt. Cmdr. Geordi La Forge", "that artifact instead", "that creature instead"),
    ],
)
def test_other_counters_instead_are_left(name, was, now):
    before, _after = _records(name)
    near = _said(before, was, now)
    held = ("abilities", "replacements")
    assert [read_own_words(near)[f] for f in held] == [near[f] for f in held]


# ── "Activate only if" ───────────────────────────────────────────────────────


def _limits(rec: dict) -> list[dict]:
    return [
        limit["data"]["condition"]
        for ability in rec["abilities"]
        for limit in ability.get("activation_restrictions") or ()
        if limit["type"] == "RequiresCondition"
    ]


def _matches(*kinds: object) -> dict:
    return {"type": "SourceMatchesFilter", "filter": _of(list(kinds))}


UNTAPPED = {"type": "SourceUntappedAttachedTo", "required_type": "Creature"}
IN_EXILE = _of(
    ["Card"],
    {"type": "Owned", "controller": "You"},
    {"type": "InZone", "zone": "Exile"},
)
LIMITED = {
    "Flywheel Racer": _matches("Creature"),
    "Second Little Pig": {
        "type": "Not",
        "condition": _matches({"Subtype": "Spirit"}),
    },
    "Krovikan Plague": UNTAPPED,
    "Veteran's Voice": UNTAPPED,
    "Dreadlight Monstrosity": {
        **_at_least({"type": "ObjectCount", "filter": IN_EXILE}, 1),
        "type": "QuantityComparison",
    },
}


@pytest.mark.parametrize(
    "name",
    [
        "Flywheel Racer",
        "Second Little Pig",
        "Krovikan Plague",
        "Veteran's Voice",
        "Dreadlight Monstrosity",
    ],
)
def test_a_limit_on_the_activation_is_no_instruction(name):
    """Phase parked it behind what the ability does; Bloodshot Trainee has it where it
    belongs."""
    before, after = _records(name)
    (trainee,) = test_phase_records("Bloodshot Trainee")
    (theirs,) = trainee["abilities"][0]["activation_restrictions"]
    (n,) = (i for i, a in enumerate(after["abilities"]) if a != before["abilities"][i])
    *front, parked = _bodies(before, n)
    ours = after["abilities"][n]
    assert parked["effect"]["type"] == "Unimplemented"
    assert _limits(after) == [LIMITED[name]]
    limit = {**theirs, "data": {"condition": LIMITED[name]}}
    assert ours["activation_restrictions"] == [limit]
    assert [b["effect"] for b in links(ours)] == [b["effect"] for b in front]


def test_an_enchanted_land_is_asked_as_phase_asks_it():
    (earthlore,) = test_phase_records("Earthlore")
    assert _limits(earthlore) == [{**UNTAPPED, "required_type": "Land"}]


@pytest.mark.parametrize(
    ("name", "was", "now"),
    [
        ("Flywheel Racer", "only if this permanent", "only once if this permanent"),
        ("Flywheel Racer", "is a creature", "was a creature"),
        ("Krovikan Plague", "creature is untapped", "creature is tapped"),
        ("Krovikan Plague", "Activate only if", "Activate this only if"),
        ("Veteran's Voice", "creature is untapped", "creature is blocked"),
        ("Dreadlight Monstrosity", "own a card in", "own a card you cast in"),
    ],
)
def test_a_limit_near_it_is_left(name, was, now):
    before, _after = _records(name)
    near = _said(before, was, now)
    if "this permanent" in was:  # phase's own words have "~" for it
        near = _said(near, was.replace("this permanent", "~"), now)
    assert _limits(read_own_words(near)) == []


def test_only_what_is_activated_has_such_a_limit():
    before, _after = _records("Flywheel Racer")
    for ability in before["abilities"]:
        ability["kind"] = "Spell"
    assert _limits(read_own_words(before)) == []


# ── What is done as it enters ────────────────────────────────────────────────


def test_what_is_done_as_it_enters():
    """Monstrous War-Leech, as phase has the line of Lich, and the "if it was kicked" as
    of Academy Drake."""
    before, after = _records("Monstrous War-Leech")
    (lich,) = test_phase_records("Lich")
    (drake,) = test_phase_records("Academy Drake")
    (ours,), theirs = after["replacements"], lich["replacements"][0]
    assert before["replacements"] == [] == after["abilities"]
    held = {"execute", "description", "condition"}
    assert ours.keys() == theirs.keys()
    assert {f: v for f, v in ours.items() if f not in held} == {
        f: v for f, v in theirs.items() if f not in held
    }
    assert ours["condition"] == drake["replacements"][0]["condition"]
    mill = ours["execute"]["effect"]
    assert (mill["type"], mill["count"]) == ("Mill", {"type": "Fixed", "value": 4})
    assert ours["execute"]["condition"] is None


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("enters, if it was", "enters, unless it was"),
        ("mill four cards", "choose a creature"),
        ("mill four cards", "mill four cards and win"),
        ("As ~ enters", "As ~ leaves"),
    ],
)
def test_other_words_as_it_enters_are_left(was, now):
    before, _after = _records("Monstrous War-Leech")
    near = _said(before, was, now)
    printed = (
        _said(near, was.replace("~", "this creature"), now) if "~" in was else near
    )
    assert read_own_words(printed)["replacements"] == []


# ── Cast from the graveyard for another cost ─────────────────────────────────

PAID = {
    "Scourge of Nel Toth": ["Mana", "Sacrifice"],
    "Squee, Dubious Monarch": ["Mana", "Exile"],
}


@pytest.mark.parametrize("name", ["Scourge of Nel Toth", "Squee, Dubious Monarch"])
def test_it_may_be_cast_from_the_graveyard_for_another_cost(name):
    """The permission phase has for Helbrute, whose cost is one more; this one stands in
    the place of the mana cost, as the one of Valgavoth, Terror Eater does."""
    _before, after = _records(name)
    (helbrute,) = test_phase_records("Helbrute")
    (valgavoth,) = test_phase_records("Valgavoth, Terror Eater")
    ours, theirs = after["static_abilities"][-1], helbrute["static_abilities"][-1]
    asks = ours["mode"]["GraveyardCastPermission"]
    form = theirs["mode"]["GraveyardCastPermission"]
    assert _but(ours, "description") == {
        **_but(theirs, "description"),
        "mode": {"GraveyardCastPermission": asks},
    }
    assert _but(asks, "extra_cost") == _but(form, "extra_cost")
    (permission,) = (
        held["ExileCastPermission"]
        for static in valgavoth["static_abilities"]
        if isinstance(held := static["mode"], dict)
    )
    assert asks["extra_cost"]["mode"] == permission["extra_cost"]["mode"]
    cost = asks["extra_cost"]["cost"]
    parts = cost["costs"] if cost["type"] == "Composite" else [cost]
    assert [part["type"] for part in parts] == PAID[name]


def test_what_is_paid_beside_the_mana():
    _before, squee = _records("Squee, Dubious Monarch")
    _before, scourge = _records("Scourge of Nel Toth")
    (helbrute,) = test_phase_records("Helbrute")
    held = [
        rec["static_abilities"][-1]["mode"]["GraveyardCastPermission"]["extra_cost"]
        for rec in (squee, scourge, helbrute)
    ]
    four, two, one = (paid["cost"] for paid in held)
    mana = {"type": "Cost", "shards": ["Red"], "generic": 3}
    assert four["costs"][0] == {"type": "Mana", "cost": mana}
    cards = {**one["filter"], "type_filters": ["Card"]}
    assert four["costs"][1] == {**one, "count": 4, "filter": cards}
    bodies = {"type": "Sacrifice", "target": _of(["Creature"]), "count": 2}
    assert two["costs"][1] == bodies


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("from your graveyard", "from your hand"),
        ("rather than paying its mana cost", "in addition to paying its mana cost"),
        ("paying its mana cost.", "paying its mana cost. If you do, draw a card."),
        ("cast this card from", "cast that card from"),
    ],
)
def test_another_permission_is_left(was, now):
    before, _after = _records("Squee, Dubious Monarch")
    near = _said(before, was, now)
    assert read_own_words(near) == near


def test_a_permission_phase_gave_to_every_spell_is_left():
    """Raffine's Guidance: phase has its cost for each spell you cast. Our grammar reads
    the line, and no law of ``WRITES_OVER`` lets one card's line write there."""
    before, after = _records("Raffine's Guidance")
    assert after == before


# ── An equip ability that costs less for some creatures ──────────────────────


def test_an_equip_ability_costs_less_for_some_creatures():
    """Ghostfire Blade says it in a line of its own; Raft Security Officer behind the
    ability itself, where phase has it."""
    before, after = _records("Ghostfire Blade")
    (officer,) = test_phase_records("Raft Security Officer")
    theirs = officer["abilities"][0]["cost_reduction"]
    (equip, parked), (ours,) = before["abilities"], after["abilities"]
    assert parked["effect"]["type"] == "Unimplemented"
    assert ours["ability_tag"] == {"type": "Equip"}
    assert _but(ours, "cost_reduction") == _but(equip, "cost_reduction")
    asks = {**theirs["condition"], "filter": _of(["Creature"], COLORLESS)}
    assert ours["cost_reduction"] == {**theirs, "amount_per": 2, "condition": asks}


def test_the_words_are_those_of_the_ability_itself():
    """Raft Security Officer says it behind the ability: our reading of those words is
    phase's own. Of two creatures (Wayta, Trainer Prodigy) neither reads it."""
    (officer,) = test_phase_records("Raft Security Officer")
    said = "costs {1} less to activate if it targets a creature with power 3 or less"
    assert LESS_FOR_SOME.run(said) == (officer["abilities"][0]["cost_reduction"], "")
    (wayta,) = test_phase_records("Wayta, Trainer Prodigy")
    assert read_own_words(wayta) == wayta


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("less to activate", "more to activate"),
        ("a colorless creature", "two colorless creatures"),
        ("equip ability costs", "equip abilities cost"),
        ("a colorless creature.", "a colorless creature. Draw a card."),
    ],
)
def test_another_cost_of_an_equip_ability_is_left(was, now):
    before, _after = _records("Ghostfire Blade")
    near = _said(before, was, now)
    assert read_own_words(near) == near


def test_which_of_two_equip_abilities_costs_less_is_not_said():
    before, _after = _records("Ghostfire Blade")
    (equip,) = (a for a in before["abilities"] if a.get("ability_tag") == EQUIP)
    before["abilities"].insert(0, json.loads(json.dumps(equip)))
    assert read_own_words(before) == before


# ── What the card just revealed is ───────────────────────────────────────────


def test_it_is_one_of_the_kinds_of_the_revealed_card():
    """Invasion of Pyrulea: phase drew the card whatever was revealed. Track Down has
    the types asked of the revealed card; "double-faced" is a slot of ours, as the one
    property phase asks beside them."""
    before, after = _records("Invasion of Pyrulea")
    (down,) = test_phase_records("Track Down")
    asked = _bodies(down)[2]["condition"]
    n = next(i for i, t in enumerate(after["triggers"]) if t["mode"] == "ChangesZone")
    drawn = [[*links(rec["triggers"][n]["execute"])][-1] for rec in (before, after)]
    was, now = (body["condition"] for body in drawn)
    land = {**asked, "card_types": ["Land"]}
    faces = {"card_types": [], "additional_filter": {"type": "DoubleFaced"}}
    assert (was, now["type"]) == (None, "Or")
    assert now["conditions"] == [land, {**asked, **faces}]
    assert _but(before, "condition") == _but(after, "condition")


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("land or double-faced card", "land or a double-faced card"),
        ("If it's a land", "If it isn't a land"),
        ("land or double-faced card", "land or legendary card"),
        ("double-faced card, draw", "double-faced card you own, draw"),
    ],
)
def test_another_kind_of_the_revealed_card_is_left(was, now):
    before, _after = _records("Invasion of Pyrulea")
    near = _said(before, was, now)
    assert read_own_words(near) == near


def test_it_is_the_revealed_card_only_where_one_was_revealed():
    told = ParseContext()
    said = "it's a land or double-faced card"
    assert condition(told).run(said) is None
    assert condition(replace(told, shown=True)).run(said) is not None


# ── Which spells cost less this turn ─────────────────────────────────────────

CHEAPER = {
    "Goblin Maskmaker": _of(["Card"], {"type": "FaceDown"}),
    "Armor Wars": _of(["Artifact"]),
    "Spellbinding Soprano": {
        "type": "Or",
        "filters": [_of(["Instant"]), _of(["Sorcery"])],
    },
    "Ballad of the Black Flag": _of(["Card"], {"type": "Historic"}),
}


def _cheaper(node: object) -> list[dict]:
    """What each line that makes spells cheaper is said of."""
    if isinstance(node, list):
        return [found for held in node for found in _cheaper(held)]
    if not isinstance(node, dict):
        return []
    own = [node["ModifyCost"]] if isinstance(node.get("ModifyCost"), dict) else []
    return own + [found for held in node.values() for found in _cheaper(held)]


@pytest.mark.parametrize(
    "name",
    [
        "Goblin Maskmaker",
        "Armor Wars",
        "Spellbinding Soprano",
        "Ballad of the Black Flag",
    ],
)
def test_only_those_spells_cost_less_this_turn(name):
    before, after = _records(name)
    (was,), (now,) = _cheaper(before["triggers"]), _cheaper(after["triggers"])
    assert was["spell_filter"] is None
    assert now == {**was, "spell_filter": CHEAPER[name]}
    assert _but(before, "spell_filter") == _but(after, "spell_filter")


@pytest.mark.parametrize(
    ("name", "like"),
    [
        ("Spellbinding Soprano", "Goblin Electromancer"),
        ("Armor Wars", "Foundry Inspector"),
        ("Ballad of the Black Flag", "Jhoira's Familiar"),
    ],
)
def test_it_is_said_of_the_spells_a_line_for_good_is(name, like):
    (rec,) = test_phase_records(like)
    (line,) = _cheaper(rec["static_abilities"])
    assert line["spell_filter"] == CHEAPER[name]


def test_a_face_down_creature_spell_is_as_phase_has_it():
    before, _after = _records("Goblin Maskmaker")
    (chisel,) = test_phase_records("Dream Chisel")
    (line,) = _cheaper(chisel["static_abilities"])
    near = _said(before, "face-down spells", "face-down creature spells")
    (now,) = _cheaper(read_own_words(near)["triggers"])
    assert now["spell_filter"] == line["spell_filter"]


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("spells you cast this turn", "spells you cast from exile this turn"),
        ("face-down spells", "face-down or red spells"),
        ("face-down spells", "spells"),
        ("cost {1} less", "cost {1} more"),
    ],
)
def test_spells_near_them_are_left(was, now):
    before, _after = _records("Goblin Maskmaker")
    near = _said(before, was, now)
    assert read_own_words(near) == near


# ── All but the first of them ────────────────────────────────────────────────


def test_counters_for_each_spell_but_the_first():
    """Outlaw Stitcher: a count less one, and never less than none, as phase has it of
    the creatures that block Balduvian War-Makers."""
    before, after = _records("Outlaw Stitcher")
    (makers,) = test_phase_records("Balduvian War-Makers")
    beyond = makers["triggers"][0]["execute"]["effect"]["power"]["value"]["inner"]
    cast = {"type": "Ref", "qty": {"type": "SpellsCast", "scope": "Controller"}}
    fewer = {**beyond, "inner": {**beyond["inner"], "inner": cast}}
    token, more = [*links(after["triggers"][0]["execute"])]
    assert token["effect"] == before["triggers"][0]["execute"]["effect"]
    assert more["effect"] == {
        "type": "PutCounter",
        "counter_type": "P1P1",
        "count": {"type": "Multiply", "factor": 2, "inner": fewer},
        "target": {"type": "LastCreated"},
    }


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("other than the first", "other than the second"),
        ("other than the first", "beyond the first"),
        ("on that token", "on that Zombie"),
        ("other than the first", "other than ~"),
    ],
)
def test_another_count_of_the_spells_is_left(was, now):
    before, _after = _records("Outlaw Stitcher")
    near = _said(before, was, now)
    assert read_own_words(near) == near
