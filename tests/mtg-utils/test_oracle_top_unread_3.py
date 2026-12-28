"""A third set of sentences of much played limited cards that phase parks or reads
otherwise (``_card_ir/oracle``): what our grammar writes for them, each beside phase's
own form for the same words, and the near sentences it leaves."""

import copy
import json

import pytest
from test_oracle_top_unread import PARENT, _at_least, _bodies, _but, _of, _said

from mtg_utils._analysis.links.own_limits import UNCOUNTED, seldom
from mtg_utils._card_ir.crosswalk.reads import filter_predicates, iter_typed_nodes
from mtg_utils._card_ir.oracle import read_own_words
from mtg_utils._card_ir.oracle.context import SELF, TRIGGERING, Named, ParseContext
from mtg_utils._card_ir.oracle.oracle_condition import condition, lower
from mtg_utils._card_ir.oracle.oracle_dispatch import read_line
from mtg_utils._card_ir.oracle.oracle_effect.sequence import sentence
from mtg_utils._card_ir.oracle.oracle_nom import whole
from mtg_utils._card_ir.oracle.oracle_target import most_among
from mtg_utils._card_ir.oracle.walk import links
from mtg_utils._card_ir.trees import build_trees
from mtg_utils.testkit import test_phase_records

SOLVED = {"type": "SourceIsSolved"}
DESTROYED, UNDER_YOU = "Destroyed", "You"


def _records(name: str) -> tuple[dict, dict]:
    """The face ``name`` as phase has it, and as we do."""
    (rec,) = (rec for rec in test_phase_records(name) if rec["name"] == name)
    return rec, read_own_words(copy.deepcopy(rec))


def _changed(name: str, was: str, now: str) -> bool:
    """Whether our parser writes anything on ``name`` with other words printed, phase's
    nodes left as they stand."""
    rec = _said(_records(name)[0], was, now)
    return read_own_words(copy.deepcopy(rec)) != rec


def _one(many: int = 1) -> dict:
    return {"type": "Fixed", "value": many}


# ── What a Case has once it is solved (CR 702.169b, 702.169c) ────────────────


# invariant: what solves a Case is typed beside it, and its static line is as before
@pytest.mark.parametrize(
    ("name", "field", "at"),
    [
        ("Case of the Gateway Express", "static_abilities", 0),
        ("Case of the Locked Hothouse", "static_abilities", 1),
        ("Case of the Lost Witness", "static_abilities", 0),
    ],
)
def test_a_static_of_a_case_waits_until_it_is_solved(name, field, at):
    before, after = _records(name)
    asked = [node["condition"] for node in after[field]]
    assert asked[at] == SOLVED
    assert [n for n, one in enumerate(asked) if one] == [at]
    rest = [_but(_but(rec, "condition"), "solve_condition") for rec in (before, after)]
    assert rest[0] == rest[1]


def test_a_replacement_of_a_case_waits_until_it_is_solved():
    before, after = _records("Case of the Pilfered Proof")
    (gated,) = after["replacements"]
    assert gated["condition"] == {"type": "OnlyIfStatic", "condition": SOLVED}
    assert _but(after, "condition") == _but(before, "condition")


def test_a_static_phase_took_for_an_instruction_is_one_again():
    """Case of the Gorgon's Kiss is a 4/4 once solved: phase has it as an ability that
    costs nothing."""
    before, after = _records("Case of the Gorgon's Kiss")
    ((taken,), (static,)) = before["abilities"], after["static_abilities"]
    assert after["abilities"] == []
    (held,) = taken["effect"]["static_abilities"]
    assert static["modifications"] == held["modifications"]
    assert (static["affected"], static["condition"]) == (SELF, SOLVED)


def test_the_lines_above_the_solved_one_are_there_at_once():
    _before, after = _records("Case of the Ransacked Lab")
    (cheaper,) = after["static_abilities"]
    assert cheaper["condition"] is None
    draws, solves = after["triggers"]
    assert draws["condition"] == SOLVED
    assert solves["condition"] == {"type": "SolveConditionMet"}


# invariant: phase gates these itself; the rule leaves them
@pytest.mark.parametrize(
    "name",
    [
        "Case of the Burning Masks",
        "Case of the Filched Falcon",
        "Case of the Stashed Skeleton",
        "Case of the Uneaten Feast",
    ],
)
def test_an_activated_ability_of_a_case_is_phases_own(name):
    """CR 702.169d: phase limits who activates it, and we write nothing beside it."""
    before, after = _records(name)
    limits = [a.get("activation_restrictions") or [] for a in after["abilities"]]
    assert {"type": "IsSolved"} in [limit for held in limits for limit in held]
    assert after == before


# invariant: refused before too, on a Case whose "To solve" phase reads
@pytest.mark.parametrize("now", ["", "Landfall — ", "Solved: "])
def test_another_word_in_front_waits_for_nothing(now):
    assert _changed("Case of the Lost Witness", "Solved — ", "Solved — ")
    assert not _changed("Case of the Lost Witness", "Solved — ", now)


# ── What solves a Case (CR 720.3a) ───────────────────────────────────────────

GATEWAY = "Case of the Gateway Express"


def _attacked(comparator: str, many: int, kind: object = "Creature") -> dict:
    """Phase's node for "<so many> <kind> attacked this turn", whoever's they are."""
    qty = {"type": "AttackedThisTurn", "scope": "All", "filter": _of([kind])}
    asks = {"lhs": {"type": "Ref", "qty": qty}, "rhs": _one(many)}
    return {"type": "QuantityComparison", "comparator": comparator, **asks}


def test_what_solves_a_case_is_typed_as_phase_types_every_other():
    before, after = _records(GATEWAY)
    assert before["solve_condition"]["type"] == "Text"
    held = {"type": "Condition", "condition": _attacked("GE", 3)}
    assert after["solve_condition"] == held
    typed = _records("Case of the Filched Falcon")[1]["solve_condition"]
    assert (typed["type"], sorted(typed["condition"])) == (
        "Condition",
        sorted(held["condition"]),
    )


# invariant: phase's own node for "none", which our grammar writes the same
def test_no_creatures_attacked_is_phases_own():
    (trig,) = _records("Keldon Twilight")[1]["triggers"]
    assert trig["condition"] == _attacked("EQ", 0)


@pytest.mark.parametrize(
    ("words", "node"),
    [
        ("no creatures attacked this turn", _attacked("EQ", 0)),
        ("two or more creatures attacked this turn", _attacked("GE", 2)),
        ("four or fewer creatures attacked this turn", _attacked("LE", 4)),
        (
            "three or more Goblins attacked this turn",
            _attacked("GE", 3, {"Subtype": "Goblin"}),
        ),
    ],
)
def test_so_many_attacked_this_turn(words, node):
    about = ParseContext()
    assert lower(whole(condition(about), words), "trigger", about) == node


@pytest.mark.parametrize(
    "now",
    [
        "Three or more creatures attacked last turn",
        "Three or more creatures attacked",
        "Three or more creatures attacked you this turn",
        "Three or more creatures blocked this turn",
        "Three or more creatures attacked or blocked this turn",
        "Three or more creatures you control attacked this turn",
        "Three creatures attacked this turn",
        "Three or more creatures attacked this turn unless you control a Goblin",
        "Three or more creatures attacked this turn. You lose 1 life",
    ],
)
def test_a_case_solved_otherwise_is_left(now):
    was = "Three or more creatures attacked this turn"
    rec = _records(GATEWAY)[0]
    for words, kind in ((was, "Condition"), (now, "Text")):
        read = read_own_words(_said(copy.deepcopy(rec), was, words))
        assert read["solve_condition"]["type"] == kind


# invariant: refused: what no arm of ours reads is left as phase has it
@pytest.mark.parametrize(
    "name", ["Case of the Burning Masks", "Case of the Market Melee"]
)
def test_a_case_that_asks_for_damage_is_left(name):
    before, after = _records(name)
    assert after["solve_condition"] == before["solve_condition"]
    assert after["solve_condition"]["type"] == "Text"


# invariant: a canary, of phase's own record
@pytest.mark.retirement_canary
def test_phase_still_leaves_what_solves_the_case_as_text_canary():
    """RETIRE-READY when it fails: phase reads "<so many> creatures attacked this turn"
    itself, and the row `so-many-attacked-this-turn` is closed."""
    assert _records(GATEWAY)[0]["solve_condition"]["type"] == "Text"


# ── A battle that is, or was, attacked (CR 508.1b) ───────────────────────────


def test_it_attacked_a_battle_this_turn():
    before, after = _records("War Historian")
    ((was,), (now,)) = before["static_abilities"], after["static_abilities"]
    assert was["condition"]["type"] == "Unrecognized"
    attacked = {"type": "AttackedThisTurn", "attacked": "Battle"}
    asks = {"type": "SourceMatchesFilter", "filter": _of([], attacked)}
    assert now == {**was, "condition": asks}


def test_the_counter_takes_the_place_of_the_boost_for_a_battle_alone():
    """Rampaging Geoderm, beside the same words of a creature that is attacking."""
    before, after = _records("Rampaging Geoderm")
    boost, counter = _bodies(after)
    assert boost["effect"] == _bodies(before)[0]["effect"]
    assert (counter["effect"]["type"], counter["effect"]["target"]) == (
        "PutCounter",
        PARENT,
    )
    asked = counter["condition"]
    assert asked["type"] == "ConditionInstead"
    (state,) = asked["inner"]["filter"]["properties"]
    assert state == {"type": "Attacking", "attacked": "Battle"}


def test_an_attack_on_a_battle_is_no_word_for_every_attack():
    """The readers of phase's tree tell the two states apart, and a condition few games
    meet is held for one."""
    ((historian,), (geoderm,)) = (
        build_trees(name, test_phase_records(name))
        for name in ("War Historian", "Rampaging Geoderm")
    )
    (static,) = [u for u in historian.units if u.origin == "static"]
    asked = static.node.condition
    assert filter_predicates(asked.filter) == ("AttackedThisTurnBattle",)
    assert seldom(asked) == UNCOUNTED
    states = {
        token
        for unit in geoderm.units
        for node in iter_typed_nodes(unit.node)
        for token in filter_predicates(node)
    }
    assert states == {"Attacking", "AttackingBattle"}


@pytest.mark.parametrize(
    ("name", "was", "now"),
    [
        ("War Historian", "attacked a battle", "attacked a player"),
        ("War Historian", "attacked a battle", "blocked a battle"),
        ("Rampaging Geoderm", "attacking a battle", "attacking a player"),
        ("Rampaging Geoderm", "attacking a battle", "attacking a planeswalker"),
        ("Rampaging Geoderm", "attacking a battle", "attacking battles"),
    ],
)
def test_what_else_is_attacked_is_left(name, was, now):
    assert _changed(name, was, was)
    assert not _changed(name, was, now)


# ── Two whole phrases behind one "target" ────────────────────────────────────


def test_a_planeswalker_that_was_activated_or_a_tapped_creature():
    before, after = _records("Cut Short")
    ((dropped,), (both,)) = _bodies(before), _bodies(after)
    assert dropped["effect"]["target"] == _of(["Planeswalker"])
    either = [
        _of(["Planeswalker"], {"type": "ActivatedThisTurn"}),
        _of(["Creature"], {"type": "Tapped"}),
    ]
    target = {"type": "Or", "filters": either}
    assert both["effect"] == {**dropped["effect"], "target": target}


OR_TAPPED = "that was activated this turn or tapped creature"


@pytest.mark.parametrize(
    "now",
    [
        "that was activated this turn or creature",
        "that was activated this turn or tapped creature you control",
        "that was activated this turn or tapped creature with flying",
        "that was activated last turn or tapped creature",
        "you control or tapped creature",
        "or tapped creature",
    ],
)
def test_a_phrase_that_may_be_said_of_both_is_left(now):
    assert _changed("Cut Short", OR_TAPPED, OR_TAPPED)
    assert not _changed("Cut Short", OR_TAPPED, now)


# invariant: refused: two phrases of which one is no whole target
def test_two_phrases_behind_another_target_are_left():
    """ "Another" might be said of both."""
    assert not _changed(
        "Cut Short", "target planeswalker", "another target planeswalker"
    )


# ── What a spell costs by what it targets (CR 601.2f) ────────────────────────


def _by_its_target(rec: dict) -> dict:
    """The static of ``rec`` that changes what spells cost."""
    costs = [s for s in rec["static_abilities"] if "ModifyCost" in s["mode"]]
    (found,) = costs
    return found


def test_the_spells_that_target_the_enchanted_player_cost_less():
    before, after = _records("Infectious Curse")
    was, now = (_by_its_target(rec)["mode"]["ModifyCost"] for rec in (before, after))
    assert was["spell_filter"] is None
    aims = {"type": "Targets", "filter": {"type": "AttachedTo"}}
    assert now == {**was, "spell_filter": _of(["Card"], aims)}


def test_the_spells_that_target_the_card_itself_are_as_phase_has_them():
    """Accursed Witch, the other face of the very card."""
    before, after = _records("Accursed Witch")
    assert after == before
    phases = _by_its_target(before)
    ((_field, ours),) = read_line(
        "Spells your opponents cast that target ~ cost {1} less to cast."
    )
    assert ours["mode"] == phases["mode"]
    assert ours["affected"] == phases["affected"]


@pytest.mark.parametrize(
    "words",
    [
        "Spells you cast that target enchanted opponent cost {1} less to cast.",
        "Spells you cast that target enchanted player cost {R} less to cast.",
        "Spells you cast that target one or more creatures cost {1} less to cast.",
        "Creature spells you cast that target enchanted player cost {1} less to cast.",
    ],
)
def test_a_cost_told_otherwise_is_left(words):
    assert read_line("Spells you cast that target ~ cost {1} less to cast.")
    assert read_line(words) is None


@pytest.mark.parametrize(
    ("joint", "read"),
    [("creature or planeswalker", True), ("creature and land", False)],
)
def test_a_spell_that_targets_one_of_two_kinds(joint, read):
    words = f"Spells you cast that target a {joint} cost {{1}} less to cast."
    assert (read_line(words) is not None) == read


# ── Doors, gifts and counters: a deed or a thing that is counted ─────────────


def test_the_unlocked_doors_are_asked_as_they_are_counted():
    """Rampaging Soulrager asks for what Misty Salon counts."""
    before, after = _records("Rampaging Soulrager")
    ((was,), (now,)) = before["static_abilities"], after["static_abilities"]
    rooms = _of([{"Subtype": "Room"}], controller="You")
    doors = {"type": "UnlockedDoorCount", "filter": rooms}
    asks = {**_at_least(doors, 2), "type": "QuantityComparison"}
    assert now == {**was, "condition": asks}


@pytest.mark.parametrize(
    "now", ["three unlocked doors", "two or more locked doors", "two or more doors"]
)
def test_other_doors_are_left(now):
    was = "two or more unlocked doors"
    assert _changed("Rampaging Soulrager", was, was)
    assert not _changed("Rampaging Soulrager", was, now)


def test_whenever_you_give_a_gift():
    before, after = _records("Jolly Gerbils")
    ((was,), (now,)) = before["triggers"], after["triggers"]
    assert "Unknown" in was["mode"], "RETIRE-READY: phase reads a gift given itself"
    by_you = {"mode": "GiveGift", "valid_target": {"type": "Controller"}}
    assert now == {**was, **by_you}


@pytest.mark.parametrize(
    "now",
    [
        "an opponent gives a gift",
        "you give gifts",
        "you give a gift to an opponent",
        "you promise a gift",
    ],
)
def test_a_gift_given_otherwise_is_left(now):
    was = "you give a gift"
    assert _changed("Jolly Gerbils", was, was)
    assert not _changed("Jolly Gerbils", was, now)


def test_the_first_time_counters_of_a_kind_are_put_there():
    """Botanical Brawler, beside Stalwart Successor's counters of any kind."""
    _before, after = _records("Botanical Brawler")
    trigger = after["triggers"][-1]
    phases = _records("Stalwart Successor")[0]["triggers"][-1]
    assert trigger["mode"] == phases["mode"] == "CounterAdded"
    kind = {"counters": {"type": "OfType", "data": "P1P1"}}
    assert trigger["condition"] == {**phases["condition"], **kind}
    (gets,) = _bodies(after)
    effect = {"type": "PutCounter", "counter_type": "P1P1", "count": _one()}
    assert gets["effect"] == {**effect, "target": SELF}


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("it's the first time", "it's the second time"),
        ("put on that permanent this turn", "put on this creature this turn"),
        ("put on that permanent this turn", "put on that permanent"),
    ],
)
def test_counters_asked_for_otherwise_are_left(was, now):
    assert _changed("Botanical Brawler", was, was)
    assert not _changed("Botanical Brawler", was, now)


def test_the_counters_are_those_of_the_event():
    words = "it's the first time counters have been put on ~ this turn"
    itself, another = Named(SELF), Named(PARENT)
    assert condition(ParseContext(event=itself)).run(words) is not None
    assert condition(ParseContext(event=another)).run(words) is None


def test_the_first_time_is_asked_of_each_deed_as_phase_has_it():
    """Captain America, Living Legend: "if it's the first time that creature has become
    tapped this turn"; Stalwart Successor: counters of any kind."""
    ctx = ParseContext(event=Named(TRIGGERING, frozenset({"creature"})))
    for phases, words in (
        (_records("Captain America, Living Legend"), "that creature has become tapped"),
        (_records("Stalwart Successor"), "counters have been put on that creature"),
    ):
        read = condition(ctx).run(f"it's the first time {words} this turn")
        assert read is not None
        assert read[1] == ""
        held = phases[0]["triggers"][-1]["condition"]
        assert lower(read[0], "trigger", ctx) == held
        assert lower(read[0], "instruction", ctx) is None


# ── The greatest of two sizes ────────────────────────────────────────────────


def _most(size: str, *, other: bool = True) -> dict:
    props = [{"type": "Another"}] if other else []
    group = {"type": "Objects", "filter": _of(["Creature"], *props, controller="You")}
    most = {"type": "PropertyAggregate", "function": "Max", "property": size}
    return {"type": "Ref", "qty": {**most, "source": group}}


def test_the_greatest_power_and_or_toughness_is_the_greater_of_the_two():
    """Freelance Muscle: phase has the event, and lets go of the boost for its X."""
    before, after = _records("Freelance Muscle")
    ((was,), (now,)) = before["triggers"], after["triggers"]
    assert _but(now, "execute") == _but(was, "execute")
    assert now["mode"] == "AttacksOrBlocks"
    ((unread,), (boost,)) = _bodies(before), _bodies(after)
    assert unread["effect"]["name"] == "where_x_binding"
    assert boost["effect"]["target"] == SELF
    most = {"type": "Max", "exprs": [_most("Power"), _most("Toughness")]}
    for size in ("power", "toughness"):
        assert boost["effect"][size]["value"]["inner"] == most


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("the greatest power among creatures you control", True),
        ("the greatest toughness and/or power among creatures you control", True),
        ("the least power and/or toughness among creatures you control", False),
        ("the greatest power and/or power among creatures you control", False),
        ("the greatest power or toughness among creatures you control", False),
    ],
)
def test_which_of_two_sizes_is_told(words, read):
    ctx = ParseContext(event=Named(SELF))
    assert (most_among(ctx).run(words) is not None) == read


def test_the_others_are_others_than_the_card_itself():
    words = "the greatest power among other creatures you control"
    assert most_among(ParseContext(event=Named(SELF))).run(words) is not None
    assert most_among(ParseContext(event=Named(PARENT))).run(words) is None


# ── The cards looked at that are cloaked (CR 701.58a) ────────────────────────


def test_two_of_the_cards_looked_at_are_cloaked():
    """Hide in Plain Sight, whose cloak is the one Expose the Culprit has."""
    before, after = _records("Hide in Plain Sight")
    (look,) = _bodies(before)
    kept, cloaks = _bodies(after)
    keeps = {"destination": "Library", "keep_count": 2}
    assert kept["effect"] == {**look["effect"], **keeps}
    culprit = [b["effect"] for b in _bodies(_records("Expose the Culprit")[0], 1)]
    (phases,) = [effect for effect in culprit if effect["type"] == "Cloak"]
    assert cloaks["effect"] == {**phases, "count": _one(2)}


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("cloak two of them", "manifest two of them"),
        ("cloak two of them", "cloak up to two of them"),
        ("cloak two of them", "cloak five of them"),
        ("on the bottom of your library in a random order", "into your graveyard"),
    ],
)
def test_a_look_that_ends_otherwise_is_left(was, now):
    assert _changed("Hide in Plain Sight", was, was)
    assert not _changed("Hide in Plain Sight", was, now)


# invariant: refused: phase has what is kept
def test_a_look_that_keeps_some_already_is_left():
    rec, _after = _records("Hide in Plain Sight")
    _bodies(rec)[0]["effect"]["keep_count"] = 1
    assert read_own_words(copy.deepcopy(rec)) == rec


# ── A payment that is asked later (CR 603.7a) ────────────────────────────────


def _later(rec: dict) -> list[dict]:
    """What the delayed trigger of ``rec`` does."""
    chains = [_bodies({"triggers": rec["triggers"]})] if rec["triggers"] else []
    chains += [_bodies(rec, n) for n in range(len(rec["abilities"]))]
    waits = [b["effect"] for held in chains for b in held]
    (delay,) = [e for e in waits if e["type"] == "CreateDelayedTrigger"]
    return [*links(delay["effect"])]


def test_what_follows_no_payment_waits_for_the_payment():
    """Koya, Death from Above, as phase has Pact of Negation's "If you don't"."""
    before, after = _records("Koya, Death from Above")
    assert [b["effect"]["type"] for b in _bodies(before)] == [
        "ChangeZone",
        "CreateDelayedTrigger",
        "ChangeZone",
    ]
    assert len(_bodies(after)) == 2
    pays, returns = _later(after)
    assert (pays["effect"]["type"], pays["optional"]) == ("PayCost", True)
    assert returns["effect"] == _bodies(before)[-1]["effect"]
    _pays, loses = _later(_records("Pact of Negation")[0])
    assert returns["condition"] == loses["condition"]


def test_what_follows_an_offer_not_taken_asks_as_phase_does():
    """ "If you don't" behind any "you may", as "If you do": Choice of Damnations has it of phase."""
    words = "You may draw a card. If you don't, discard a card."
    parked = {"type": "Unimplemented", "name": "x", "description": words}
    body = {**_bodies(_records("Pact of Negation")[0])[0], "effect": parked}
    rec = {"abilities": [{**body, "sub_ability": None, "description": words}]}
    offers, discards = _bodies(read_own_words(rec))
    assert (offers["effect"]["type"], offers["optional"]) == ("Draw", True)
    damned = _bodies(_records("Choice of Damnations")[0])
    (phases,) = [b["condition"] for b in damned if b.get("condition")]
    assert discards["condition"] == phases


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("If you don't, return", "If you do, return"),
        ("If you don't, return", "Return"),
        ("you may pay {3}{B}", "you may pay {4}{B}"),
        ("the next end step", "your next upkeep"),
    ],
)
def test_words_that_are_not_phases_own_move_nothing(was, now):
    assert _changed("Koya, Death from Above", was, was)
    assert not _changed("Koya, Death from Above", was, now)


# ── A trigger with a limit inside what is handed out ─────────────────────────


def _times(rec: dict) -> tuple[dict | None, list[str]]:
    """The limit of the trigger the first static of ``rec`` hands out, and what the
    trigger does."""
    given = rec["static_abilities"][0]["modifications"][-1]["trigger"]
    held = json.dumps(given["execute"])
    parked = held.count('"Unimplemented"')
    return given.get("constraint"), ["parked"] * parked


def test_the_trigger_it_hands_out_works_twice_each_turn():
    before, after = _records("Nadu, Winged Wisdom")
    assert _times(before)[0] is None
    assert _times(before)[1]
    assert _times(after) == ({"type": "MaxTimesPerTurn", "max": 2}, [])


@pytest.mark.parametrize(
    "now", ["only twice each game", "only twice", "only on your turn"]
)
def test_another_limit_is_left(now):
    was = "only twice each turn"
    assert _changed("Nadu, Winged Wisdom", was, was)
    assert not _changed("Nadu, Winged Wisdom", was, now)


# invariant: refused: the limit is there
def test_a_trigger_that_has_a_limit_keeps_it():
    rec, _after = _records("Nadu, Winged Wisdom")
    given = rec["static_abilities"][0]["modifications"][0]["trigger"]
    given["constraint"] = {"type": "OncePerTurn"}
    assert read_own_words(copy.deepcopy(rec)) == rec


# ── The cards that were destroyed this way ───────────────────────────────────


def _of_the_destroyed(*kinds: str) -> dict:
    lies = _of([*kinds], {"type": "InZone", "zone": "Graveyard"})
    of = {"type": "TrackedSetFiltered", "id": 0, "filter": lies}
    return {**of, "caused_by": DESTROYED}


@pytest.mark.parametrize(
    ("name", "at"), [("Zero Point Ballad", 2), ("Necromantic Selection", 1)]
)
def test_one_creature_card_destroyed_this_way_comes_back(name, at):
    before, after = _records(name)
    assert _bodies(before)[at]["effect"]["type"] == "Unimplemented"
    effect = _bodies(after)[at]["effect"]
    assert effect["type"] == "ChangeZone"
    assert (effect["origin"], effect["destination"]) == ("Graveyard", "Battlefield")
    assert effect["enters_under"] == UNDER_YOU
    assert effect["target"] == _of_the_destroyed("Creature")


def test_each_card_destroyed_this_way_comes_back():
    """Sorin's "each card", beside Living Death's own of the cards exiled."""
    _before, after = _records("Sorin, Lord of Innistrad")
    back = _bodies(after, 2)[1]["effect"]
    assert back["type"] == "ChangeZoneAll"
    assert back["target"] == _of_the_destroyed("Card")
    phases = [b["effect"] for b in _bodies(_records("Living Death")[0])]
    (exiled,) = [e for e in phases if "caused_by" in e.get("target", {})]
    assert exiled["type"] == back["type"]
    assert {**exiled["target"], "caused_by": DESTROYED}.keys() == back["target"].keys()


BURIED = "a creature card put into a graveyard this way"


@pytest.mark.parametrize(
    "now",
    [
        "a creature card with mana value 3 or less put into a graveyard this way",
        "a creature card put into your graveyard this way",
        "two creature cards put into a graveyard this way",
        "a creature card exiled this way",
    ],
)
def test_other_cards_that_come_back_are_left(now):
    assert _changed("Zero Point Ballad", BURIED, BURIED)
    assert not _changed("Zero Point Ballad", BURIED, now)


def test_nothing_was_destroyed_that_could_come_back():
    words = f"return {BURIED} to the battlefield under your control"
    assert sentence(ParseContext(destroyed=True), words) is not None
    assert sentence(ParseContext(), words) is None


@pytest.mark.parametrize(
    ("kind", "still"), [("LoseLife", True), ("Sacrifice", False), ("Mill", False)]
)
def test_what_else_went_to_a_graveyard_since_was_not_destroyed(kind, still):
    then = ParseContext(destroyed=True).having_done({"effect": {"type": kind}})
    assert then.destroyed == still


# ── What each opponent chooses and sacrifices ────────────────────────────────


def test_each_opponent_sacrifices_the_one_they_chose():
    """Fatal Grudge: the chooser is who sacrifices, as phase says it on both parts of
    Global Ruin, and the card is yours to draw."""
    before, after = _records("Fatal Grudge")
    was = _bodies(before)
    chooses, sacrifices, draws = _bodies(after)
    assert chooses["effect"] == was[0]["effect"]
    assert sacrifices["effect"] == {
        "type": "Sacrifice",
        "target": PARENT,
        "count": _one(),
    }
    scopes = [b.get("player_scope") for b in (chooses, sacrifices, draws)]
    assert scopes == [{"type": "Opponent"}, {"type": "Opponent"}, None]
    both = _bodies(_records("Global Ruin")[0])[:2]
    assert [b["player_scope"] for b in both] == [{"type": "All"}] * 2


@pytest.mark.parametrize(
    "now", ["and exiles it", "and sacrifices them", "and sacrifices another"]
)
def test_what_else_is_done_with_it_is_left(now):
    was = "and sacrifices it"
    assert _changed("Fatal Grudge", was, was)
    assert not _changed("Fatal Grudge", was, now)


@pytest.mark.parametrize(
    ("whose", "read"), [("a creature they control", True), ("a creature", False)]
)
def test_the_one_each_chooses_is_their_own(whose, read):
    words = f"each opponent chooses {whose} and sacrifices it"
    assert (sentence(ParseContext(), words) is not None) == read


# ── Phase's own reading of these cards, as it stands ─────────────────────────


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    "name",
    [
        "Fatal Grudge",
        "Freelance Muscle",
        "Hide in Plain Sight",
        "Infectious Curse",
        "Koya, Death from Above",
        "Nadu, Winged Wisdom",
        "Necromantic Selection",
        "Sorin, Lord of Innistrad",
        "Zero Point Ballad",
    ],
)
def test_phase_still_reads_it_otherwise_canary(name):
    """RETIRE-READY when it fails: phase writes what we do, and the row of the rule in
    ``our-parser-rules.tsv`` says so."""
    before, after = _records(name)
    assert after != before, f"RETIRE-READY — {name}"


# invariant: a canary: it fails once phase gates them
@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    "name",
    [
        "Case of the Gateway Express",
        "Case of the Gorgon's Kiss",
        "Case of the Locked Hothouse",
        "Case of the Lost Witness",
        "Case of the Pilfered Proof",
    ],
)
def test_phase_still_drops_the_solved_of_a_static_canary(name):
    """RETIRE-READY when it fails: phase's main has the form since 2026-12-26 (#12853),
    and the pin that brings it retires our part for statics and replacements."""
    (before,) = (rec for rec in test_phase_records(name) if rec["name"] == name)
    said = json.dumps([before["static_abilities"], before["replacements"]])
    assert '"SourceIsSolved"' not in said, f"RETIRE-READY — {name}"
