"""Sentence patterns two cards or more print and phase leaves unread, or reads
otherwise (``_card_ir/oracle``): what our grammar writes for each, in phase's own form;
phase's own record for the cards it reads; and the sentences one word away."""

import copy
import json

import pytest

from mtg_utils._card_ir.oracle import oracle_nom, read_own_words
from mtg_utils._card_ir.oracle.assembly import all_said
from mtg_utils._card_ir.oracle.context import (
    PARENT,
    SELF,
    SO_MUCH,
    TRIGGERING,
    Named,
    ParseContext,
    of_trigger,
)
from mtg_utils._card_ir.oracle.oracle_dispatch import (
    compared,
    lines,
    of_a_trigger,
    of_an_ability,
    read_line,
)
from mtg_utils._card_ir.oracle.oracle_effect.sequence import sentence
from mtg_utils._card_ir.oracle.oracle_trigger import named_by
from mtg_utils._card_ir.oracle.walk import Place, links, parked, places
from mtg_utils.testkit import test_phase_records

YOU = {"type": "Controller"}
PERFORMED = {"type": "EffectOutcome", "signal": "OptionalEffectPerformed"}


def _records(name: str) -> tuple[dict, dict]:
    """The face ``name`` as phase has it, and as we do."""
    (rec,) = (rec for rec in test_phase_records(name) if rec["name"] == name)
    return rec, read_own_words(copy.deepcopy(rec))


def _slim(node: object) -> object:
    """``node`` without the fields at rest and the printed words."""
    if isinstance(node, list):
        return [_slim(held) for held in node]
    if not isinstance(node, dict):
        return node
    return {
        name: _slim(held)
        for name, held in node.items()
        if name not in ("description", "kind")
        and held is not None
        and held is not False
        and held not in ("", [], {})
    }


def _fixed(many: int) -> dict:
    return {"type": "Fixed", "value": many}


def _ref(kind: str, **held: object) -> dict:
    return {"type": "Ref", "qty": {"type": kind, **held}}


def _kind(*types: object, **held: object) -> dict:
    return {"type": "Typed", "type_filters": list(types), **held}


def _sub(name: str) -> dict:
    return {"Subtype": name}


def _reads_as_phase(name: str, *begins: str) -> None:
    """Each line of ``name`` that begins so is read, and as phase has it."""
    rec, _ours = _records(name)
    told = [line for line in lines(rec) if line.words.startswith(begins)]
    assert len(told) == len(begins)
    for line in told:
        read = read_line(line.words)
        assert read is not None, line.words
        assert compared(line, read) == []


def _refused(near: str, was: str, now: str) -> None:
    """A line that is read, and not with ``was`` said as ``now``."""
    assert read_line(near) is not None, near
    assert was in near
    assert read_line(near.replace(was, now)) is None, near.replace(was, now)


def _chain(name: str, has: str, *, was: bool = False) -> list[dict]:
    """The instructions of the ability of ``name`` whose words hold ``has``, ours or, as
    they ``was``, phase's."""
    stand = [p for p in places(_records(name)[0 if was else 1]) if has in p.words]
    return [*links(stand[-1].head)]


def _effects(chain: list[dict]) -> list:
    return [_slim(body["effect"]) for body in chain]


def _said(words: str, **told: object) -> list[dict] | None:
    """The effects of one sentence, with what ``told`` says was named before."""
    read = sentence(ParseContext(**told), words)
    return read and [_slim(clause.body.effect) for clause in read.clauses]


# ── This card cast from the graveyard for another cost (CR 118.9) ────────────


def _for_another_cost(mana: dict, **held: object) -> dict:
    cost = {"cost": {"type": "Mana", "cost": mana}, "mode": "Alternative"}
    may = {"frequency": "Unlimited", "play_mode": "Cast", "extra_cost": cost}
    return {
        "mode": {"GraveyardCastPermission": {**may, **held}},
        "affected": SELF,
        "active_zones": ["Graveyard"],
    }


def test_this_card_is_cast_from_the_graveyard_while_a_giant_is_there():
    """Phase had the condition alone, of a static that does nothing."""
    before, after = _records("Glimpse the Cosmos")
    (empty,), (static,) = before["static_abilities"], after["static_abilities"]
    assert empty["modifications"] == []
    blue = {"type": "Cost", "shards": ["Blue"], "generic": 0}
    exiled = {"graveyard_destination_replacement": "Exile"}
    made = {
        **_for_another_cost(blue, **exiled),
        "condition": _slim(empty["condition"]),
    }
    assert _slim(static) == made


AT_ALL_TIMES = (
    "You may cast this card from your graveyard by paying {2}{W} rather than paying "
    "its mana cost. If you cast this card this way and it would be put into your "
    "graveyard, exile it instead."
)


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("rather than paying its mana cost", "in addition to paying its other costs"),
        ("from your graveyard", "from exile"),
        ("this card from", "spells from"),
        ("exile it instead", "exile it"),
        ("into your graveyard", "into your hand"),
    ],
)
def test_a_card_cast_otherwise_is_left(was, now):
    _refused(AT_ALL_TIMES, was, now)


# ── A replacement under a condition ──────────────────────────────────────────


def _only_if(qty: dict, comparator: str, many: int) -> dict:
    asked = {"lhs": qty, "comparator": comparator, "rhs": _fixed(many)}
    return {"type": "OnlyIfQuantity", **asked}


def test_the_damage_is_more_while_something_left_the_battlefield():
    """Phase has the damage and not when; nothing else of it changes."""
    before, after = _records("Aether Revolt")
    (held,), (node,) = before["replacements"], after["replacements"]
    assert held["condition"] is None
    yours = _kind("Permanent", controller="You")
    left = _ref("ZoneChangeCountThisTurn", **{"from": "Battlefield"}, filter=yours)
    assert _slim(node["condition"]) == _only_if(left, "GE", 1)
    assert {**node, "condition": None} == held


@pytest.mark.parametrize(
    "name", ["Anthem of Rakdos", "Lyzolda, the Blood Witch Avatar"]
)
def test_the_damage_is_twice_as_much_with_no_cards_in_hand(name):
    """A static that did nothing, put where a replacement stands."""
    before, after = _records(name)
    assert len(before["static_abilities"]) == 1
    assert after["static_abilities"] == []
    (node,) = after["replacements"]
    assert _slim(node) == {
        "event": "DamageDone",
        "mode": {"type": "Mandatory"},
        "damage_modification": {"type": "Double"},
        "damage_source_filter": {"type": "Typed", "controller": "You"},
        "condition": _only_if(_ref("HandSize", player=YOU), "EQ", 0),
    }
    assert "no cards in hand" in node["description"]


def test_an_empty_static_that_asks_something_else_stays():
    """Phase's own condition and the one read must be the same: where they differ, one
    of the two is wrong."""
    rec = copy.deepcopy(_records("Anthem of Rakdos")[0])
    (held,) = rec["static_abilities"]
    held["condition"]["rhs"] = _fixed(1)
    assert read_own_words(copy.deepcopy(rec))["static_abilities"] == [held]


# invariant: our grammar writes phase's own node for these
@pytest.mark.parametrize(
    ("name", "begins"),
    [
        ("Narnam Renegade", "Revolt"),
        ("Greenwheel Liberator", "Revolt"),
        ("Putrid Pals", "Disappear"),
        ("Goblin Boarders", "Raid"),
        ("Cruel Administrator", "Raid"),
    ],
)
def test_a_line_phase_reads_is_read_as_it_does(name, begins):
    _reads_as_phase(name, begins)


WHILE_LEFT = (
    "As long as you control an Island, if a source you control would deal damage to a "
    "player, it deals double that damage to that player instead."
)
ENTERS = "~ enters with two +1/+1 counters on it if an Elf died this turn."


@pytest.mark.parametrize(
    ("near", "was", "now"),
    [
        (WHILE_LEFT, "As long as", "If"),
        (WHILE_LEFT, "you control an Island", "it's your turn"),
        (WHILE_LEFT, "to that player instead", "to that player"),
        (WHILE_LEFT, "if a source", "whenever a source"),
        (ENTERS.replace("an Elf", "a creature"), " if ", " unless "),
        (ENTERS.replace("an Elf", "a creature"), "a creature died", "it was foretold"),
    ],
)
def test_a_replacement_under_another_condition_is_left(near, was, now):
    _refused(near, was, now)


# ── Mana of any color for some spells (CR 609.4b) ────────────────────────────


@pytest.mark.parametrize(
    ("name", "spells"),
    [
        ("Case File Auditor", _kind(_sub("Case"))),
        ("Oath of Nissa", _kind("Planeswalker")),
        ("Unexpected Potential", {"type": "HasChosenName"}),
    ],
)
def test_mana_is_of_any_color_for_some_spells(name, spells):
    before, after = _records(name)
    assert before["static_abilities"] == []
    (static,) = after["static_abilities"]
    of_any = {"spell_filter": spells, "concession": "AnyColor"}
    mode = {"SpendManaAsAnyColor": of_any}
    assert _slim(static) == {"mode": mode, "affected": YOU}
    parked = [a for a in after["abilities"] if a["effect"]["type"] == "Unimplemented"]
    assert parked == []


def test_mana_for_some_spells_is_written_as_phase_does():
    """Vizier of the Menagerie, "You can spend mana of any type to cast creature
    spells": phase's own record says which spells, and what the mana counts as."""
    (phases,) = (
        static["mode"]["SpendManaAsAnyColor"]
        for static in test_phase_records("Vizier of the Menagerie")[0][
            "static_abilities"
        ]
        if "SpendManaAsAnyColor" in static["mode"]
    )
    (ours,) = _records("Oath of Nissa")[1]["static_abilities"]
    assert ours["mode"]["SpendManaAsAnyColor"].keys() == phases.keys()


@pytest.mark.parametrize("name", ["Nyota Uhura, Communications", "Ominous Lockbox"])
def test_the_chosen_number_is_what_phase_has_of_it(name):
    """ "Casts a spell with mana value equal to the chosen number", on two cards phase
    reads."""
    (record,) = test_phase_records(name)
    (cast,) = (t for t in record["triggers"] if t["mode"] == "SpellCast")
    (number,) = cast["valid_card"]["properties"]
    assert number == {"type": "Cmc", "comparator": "EQ", "value": _ref("ChosenNumber")}


FOR_SPELLS = (
    "You may spend mana as though it were mana of any color to cast Elf spells."
)


def test_the_number_of_the_spells_is_the_chosen_one():
    """Its first line, a choice before the game, stays as phase left it."""
    (static,) = _records("Emissary's Ploy")[1]["static_abilities"]
    (number,) = static["mode"]["SpendManaAsAnyColor"]["spell_filter"]["properties"]
    assert number == {"type": "Cmc", "comparator": "EQ", "value": _ref("ChosenNumber")}


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("Elf spells", "that spell"),
        ("Elf spells", "spells"),
        ("Elf spells", "Elf spells or to activate abilities of Elves"),
        ("spend mana", "spend mana from snow sources"),
        ("You may", "Each player may"),
    ],
)
def test_mana_spent_otherwise_is_left(was, now):
    _refused(FOR_SPELLS, was, now)


# ── As many, and as much, as the event is of ─────────────────────────────────


def test_as_many_cards_and_as_much_life_as_damage_was_dealt():
    """In the ability a creature is given, of the damage dealt to it."""
    chain = _chain("Requiem Monolith", "Whenever ~ is dealt damage")
    draw = {"type": "Draw", "count": SO_MUCH, "target": YOU}
    assert _effects(chain) == [draw, {"type": "LoseLife", "amount": SO_MUCH}]


# invariant: phase says it so of these, and the grammar reads what it did not
@pytest.mark.parametrize(
    "name", ["Body of Knowledge", "Filthy Cur", "Armadillo Cloak", "Exquisite Blood"]
)
def test_phase_has_the_same_amount(name):
    rec, _ours = _records(name)
    (place,) = [p for p in places(rec) if p.trig]
    at = place.words.index(", ") + 2
    read = sentence(named_by(place.trig), place.words, at)
    assert read is not None
    assert [_slim(c.body.effect) for c in read.clauses] == _effects([place.head])


def test_what_hangs_on_the_mill_waits_for_it():
    """Phase reads "that many" and lets go of the "If you do" behind it."""
    before = _chain("Barrowgoyf", "you may mill that many", was=True)
    after = _chain("Barrowgoyf", "you may mill that many")
    assert before[1].get("condition") is None
    assert after[1]["condition"] == PERFORMED


@pytest.mark.parametrize(
    "words",
    [
        "draw a card, then discard that many cards.",
        "you gain 2 life and draw that many cards.",
        "discard two cards and draw that many cards.",
    ],
)
def test_that_many_may_be_what_was_done_before(words):
    assert _said("draw that many cards and lose that much life.", much=SO_MUCH)
    assert _said(words.replace("that many", "two"), much=SO_MUCH)
    assert _said(words, much=SO_MUCH) is None


def test_an_event_of_no_amount_has_no_that_many():
    """A creature that enters is not so much of anything."""
    assert _said("draw that many cards.") is None
    enters = {"mode": "ChangesZone", "valid_card": SELF, "destination": "Battlefield"}
    assert named_by({**enters, "description": "When ~ enters, "}).much is None


# ── Some of what the spell tapped ────────────────────────────────────────────


def test_up_to_as_many_as_was_paid_of_those_the_spell_tapped():
    """Those it tapped itself: one that was tapped before is none of them."""
    chain = _chain("Suppression Ray", "tapped this way")
    was = _chain("Suppression Ray", "tapped this way", was=True)
    assert [parked(body) is not None for body in was] == [False, False, True, False]
    chosen = chain[2]
    tapped = {"type": "TrackedSetFiltered", "id": 0, "caused_by": "Tapped"}
    assert _slim(chosen["effect"]) == {
        "type": "TargetOnly",
        "target": {**tapped, "filter": _kind("Creature")},
    }
    assert chosen["multi_target"] == {"min": 0, "max": SO_MUCH}
    assert chosen["condition"] == PERFORMED
    assert chosen["target_choice_timing"] == "Resolution"
    assert chain[3] == was[3]


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("tapped this way", "untapped this way"),
        ("tapped this way", "revealed this way"),
        ("up to that many creatures", "that many creatures"),
        ("creatures tapped", "creatures you control tapped"),
    ],
)
def test_others_of_what_was_done_are_left(was, now):
    words = "choose up to that many creatures tapped this way."
    assert _said(words, much=SO_MUCH)
    assert _said(words.replace(was, now), much=SO_MUCH) is None


# ── One, and each other that shares a quality with it ────────────────────────


def _shares(quality: str) -> dict:
    return {"type": "SharesQuality", "quality": quality, "reference": TRIGGERING}


def test_the_equipped_creature_and_each_other_of_its_types():
    """The one that attacks, and each other than that one: not other than the card."""
    one, others = _chain("Holy Frazzle-Cannon", "each other creature")
    counter = {"counter_type": "P1P1", "count": _fixed(1)}
    beside = [{"type": "OtherThanTriggerObject"}, _shares("CreatureType")]
    kind = _kind("Creature", controller="You", properties=beside)
    assert _effects([one, others]) == [
        {"type": "PutCounter", **counter, "target": TRIGGERING},
        {"type": "PutCounterAll", **counter, "target": kind},
    ]


ON_BOTH = (
    "put a +1/+1 counter on that creature and each other creature you control that "
    "shares a creature type with it."
)


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("each other creature", "each creature"),
        ("with it", "with the chosen creature"),
        ("each other creature", "target creature"),
        ("a creature type", "a creature name"),
    ],
)
def test_another_group_beside_it_is_left(was, now):
    event = Named(TRIGGERING, frozenset({"creature", "permanent"}))
    assert _said(ON_BOTH, event=event)
    assert _said(ON_BOTH.replace(was, now), event=event) is None


def test_that_creature_of_an_instruction_before_has_no_group_beside_it():
    """Its others are told apart by phase's word for the event's object, which a target
    chosen before is not."""
    kinds = frozenset({"creature", "permanent"})
    assert _said(ON_BOTH, event=Named(TRIGGERING, kinds))
    assert _said(ON_BOTH, last=Named(PARENT, kinds)) is None


def test_a_target_and_its_group_get_counters_as_they_are_dealt_damage():
    """The same words of a target, whose others are told apart from it by phase's word
    for the target."""
    words = "put a +1/+1 counter on target creature and each other creature that "
    one, others = _said(f"{words}shares a color with it.") or ()
    assert one["target"] == _kind("Creature")
    distinct, shares = others["target"]["properties"]
    assert distinct == {"type": "DistinctFrom", "reference": PARENT}
    assert shares == {**_shares("Color"), "reference": PARENT}


# ── A card that died as a creature comes back as something else ──────────────


def test_they_were_a_creature_and_are_an_artifact_now():
    """A card called by three names is "they"; the form is that of phase's own on the
    cards below, which are an "it"."""
    (trig,) = _records("Tom, Bert, and William")[1]["triggers"][:1]
    assert trig["condition"] == {"type": "WasType", "card_type": "Creature"}
    back, turned = _chain("Tom, Bert, and William", "They're an artifact")
    assert back["effect"]["type"] == "ChangeZone"
    assert (back["effect"]["destination"], back["effect"]["target"]) == (
        "Battlefield",
        SELF,
    )
    assert _slim(turned["effect"]) == {
        "type": "Animate",
        "types": ["Artifact"],
        "remove_types": ["Creature"],
        "target": {"type": "None"},
    }
    assert (turned["duration"], turned["entry_onset"]) == ("Permanent", "WithEntry")


@pytest.mark.parametrize("name", ["Enduring Curiosity", "Enduring Vitality"])
def test_phase_turns_it_into_an_enchantment_in_the_same_way(name):
    trig = _records(name)[0]["triggers"][-1]
    place = Place(trig["execute"], trig["description"], trig, own=True)
    assert "It's an enchantment" in place.words
    assert all_said(place) == []


def _with_other_words(name: str, was: str, now: str) -> tuple[dict, dict]:
    """The first trigger of ``name`` that holds ``was``, said as ``now``: as phase left
    it, and as we have it."""
    text = json.dumps(_records(name)[0], ensure_ascii=False)
    assert was in text
    rec = json.loads(text.replace(was, now))
    ours = read_own_words(copy.deepcopy(rec))
    [at] = [
        n for n, trig in enumerate(rec["triggers"]) if now in str(trig["description"])
    ]
    return rec["triggers"][at], ours["triggers"][at]


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("They're an artifact", "It's an artifact"),
        ("They're an artifact", "They're an Aura with flying"),
        ("return them to the battlefield", "return them to their owner's hand"),
        ("if they were a creature", "if they were an artifact"),
    ],
)
def test_a_card_that_comes_back_otherwise_is_left(was, now):
    theirs, ours = _with_other_words("Tom, Bert, and William", was, now)
    assert any(parked(body) for body in links(theirs["execute"]))
    assert ours == theirs


# ── A player gets more of the counters they would get ────────────────────────


@pytest.mark.parametrize(
    ("name", "many", "kind"),
    [
        ("Izzet Generatorium", {"type": "Plus", "value": 1}, "energy"),
        ("Aether Refinery", {"type": "Times", "factor": 2}, "energy"),
        ("Winding Constrictor", {"type": "Plus", "value": 1}, None),
    ],
)
def test_you_get_more_of_what_you_would_get(name, many, kind):
    """{E} is a kind of counter (CR 107.14), named where phase names +1/+1 (Hardened
    Scales); "one or more counters" are of any kind and name none."""
    held = [_slim(node) for node in _records(name)[1]["replacements"]]
    event = {"event": "AddCounter", "mode": {"type": "Mandatory"}}
    made = {**event, "valid_player": "You", "quantity_modification": many}
    if kind:
        made["counter_match"] = {"type": "OfType", "data": kind}
    assert held[-1] == made


def test_phase_names_the_kind_of_a_replaced_counter_in_that_field():
    (scales,) = _records("Hardened Scales")[0]["replacements"]
    assert scales["counter_match"] == {"type": "OfType", "data": "P1P1"}


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("you would get", "an opponent would get"),
        ("one or more {E}", "one or more poison counters"),
        (" instead", ""),
        ("plus one {E}", "plus one poison counter"),
    ],
)
def test_other_counters_of_a_player_are_left(was, now):
    _refused(
        "If you would get one or more {E}, you get that many plus one {E} instead.",
        was,
        now,
    )


# ── What is done in place of untapping ───────────────────────────────────────


def test_a_counter_goes_in_place_of_the_untapping():
    """Phase gives it as a spell that does nothing; its own form is that of a replacement
    an object is given, in its controller's untap step."""
    (static,) = _records("Bewitching Leechcraft")[1]["static_abilities"]
    (gives,) = static["modifications"]
    assert gives["type"] == "GrantReplacement"
    held = gives["replacement"]
    winds = _records("Freyalise's Winds")[0]["replacements"][0]
    assert held["condition"] == winds["condition"]
    assert (held["event"], held["valid_card"]) == ("Untap", SELF)
    takes, untaps = links(held["execute"])
    assert _slim(takes["effect"]) == {
        "type": "RemoveCounter",
        "counter_type": "P1P1",
        "count": _fixed(1),
        "target": SELF,
    }
    assert (untaps["effect"]["type"], untaps["condition"]) == (
        "SetTapState",
        PERFORMED,
    )


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("would untap", "would become untapped"),
        ("remove a", "you may remove a"),
        (" instead", ""),
        ("your untap step", "your upkeep"),
    ],
)
def test_an_untapping_replaced_otherwise_is_left(was, now):
    _refused(
        "If ~ would untap during your untap step, remove a +1/+1 counter from it instead.",
        was,
        now,
    )


# ── So many counters as it died, and a copy of it later ──────────────────────


def _had(kind: str) -> dict:
    return _ref("CountersOn", scope={"type": "EventSource"}, counter_type=kind)


def test_half_the_counters_it_had_go_on_the_copy():
    (trig,) = _records("Ochre Jelly")[1]["triggers"]
    assert trig["condition"] == {
        "type": "QuantityComparison",
        "lhs": _had("P1P1"),
        "comparator": "GE",
        "rhs": _fixed(2),
    }
    later = trig["execute"]["effect"]
    assert later["condition"] == {"type": "AtNextPhase", "phase": "End"}
    copied = _slim(later["effect"]["effect"])
    half = {"type": "DivideRounded", "inner": _had("P1P1"), "divisor": 2}
    enters = {"type": "AddCounterOnEnter", "counter_type": "P1P1"}
    assert copied == {
        "type": "CopyTokenOf",
        "target": TRIGGERING,
        "owner": YOU,
        "count": _fixed(1),
        "additional_modifications": [{**enters, "count": {**half, "rounding": "Down"}}],
    }


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("had two or more", "had two or fewer"),
        ("it had two", "it has two"),
        ("on it, rounded down", "on it"),
        ("half that many", "that many"),
        ("half that many +1/+1", "half that many flying"),
        ("at the beginning of the next end step", "at end of combat"),
        ("The token enters", "The creature enters"),
    ],
)
def test_other_counts_of_what_it_had_are_left(was, now):
    theirs, ours = _with_other_words("Ochre Jelly", was, now)
    assert parked(theirs["execute"]) is not None
    assert ours == theirs


#: What stands in "When ~ dies, if it had two or more +1/+1 counters on it, ...".
COPY = "create a token that's a copy of it"
LATER = "at the beginning of the next end step"
HALF = "The token enters with half that many +1/+1 counters on it, rounded down."
DIES = {"event": Named(SELF), "had": "P1P1"}


@pytest.mark.parametrize(
    ("words", "waits", "counters"),
    [
        (f"{COPY}.", False, None),
        (f"{COPY} {LATER}.", True, None),
        (f"{COPY}. {HALF}", False, "DivideRounded"),
        (f"{COPY} {LATER}. {HALF}", True, "DivideRounded"),
        (
            f"{COPY}. The token enters with two +1/+1 counters on it.",
            False,
            "Fixed",
        ),
    ],
)
def test_the_copy_the_delay_and_the_counters_are_read_apart(words, waits, counters):
    [effect] = _said(words, **DIES) or ()
    if waits:
        assert effect["type"] == "CreateDelayedTrigger"
        assert effect["condition"] == {"type": "AtNextPhase", "phase": "End"}
        effect = effect["effect"]["effect"]
    assert (effect["type"], effect["target"]) == ("CopyTokenOf", TRIGGERING)
    enters = effect.get("additional_modifications") or [{}]
    assert (enters[0].get("count") or {}).get("type") == counters


def test_half_that_many_is_half_of_what_the_condition_counted():
    """No condition counted them, or it counted another kind: how many they are is not
    said."""
    assert _said(f"{COPY}. {HALF}", **DIES)
    assert _said(f"{COPY}. {HALF}", event=Named(SELF)) is None
    assert _said(f"{COPY}. {HALF}", event=Named(SELF), had="M1M1") is None


@pytest.mark.parametrize(
    ("name", "has"),
    [
        ("Blood Frenzy", LATER),
        ("Compy Swarm", "a tapped token that's a copy of ~"),
        ("Ondu Spiritdancer", "a token that's a copy of it"),
        ("Splitting Slime", "a token that's a copy of ~"),
    ],
)
def test_each_piece_is_written_as_phase_writes_it(name, has):
    """One piece each that another card prints, held to phase's own record."""
    [place] = [p for p in places(_records(name)[0]) if has in p.words and p.own]
    assert all_said(place) == []


def test_a_token_enters_with_counters_by_phases_field_for_it():
    """Held to phase's own of Printlifter Ooze, whose "other creatures" are other than
    the token: phase counts others than the card, so those words are left."""
    (trig,) = _records("Printlifter Ooze")[0]["triggers"]
    theirs = _slim(trig["execute"]["effect"])
    [[_kind_of, many]] = theirs["enter_with_counters"]
    del many["qty"]["filter"]["properties"]
    words = (
        "create a 0/0 green Ooze creature token with trample. The token enters with X "
        "+1/+1 counters on it, where X is the number of other creatures you control."
    )
    assert _said(words.replace("other ", "")) == [theirs]
    assert _said(words) is None


@pytest.mark.parametrize(
    "words",
    [
        "draw a card. The token enters with two +1/+1 counters on it.",
        "create two Treasure tokens. The token enters with two +1/+1 counters on it.",
        f"draw a card and sacrifice ~ {LATER}.",
    ],
)
def test_counters_of_no_one_token_and_two_that_may_wait_are_left(words):
    """Of which token is not said, or whether the first waits as well."""
    first, _dot, _more = words.partition(". ")
    assert _said(f"{first.removesuffix('.').removesuffix(f' {LATER}')}.")
    assert _said(words) is None


def test_a_card_that_moves_later_is_left():
    """Phase tells which card, and from where, in several ways for the same words."""
    for what in ("draw a card", "destroy it", "sacrifice it"):
        assert _said(f"{what} {LATER}.", event=Named(SELF))
    back = "return it to the battlefield under its owner's control"
    assert _said(f"{back}.", event=Named(SELF))
    assert _said(f"{back} {LATER}.", event=Named(SELF)) is None


# ── Two named objects returned by one verb ───────────────────────────────────


def test_the_target_and_the_sacrificed_card_come_back_in_one_delayed_trigger():
    [spell] = _records("Rescue from the Underworld")[1]["abilities"]
    _target, later, exiled = links(spell)
    assert later["effect"]["condition"] == {
        "type": "AtNextPhaseForPlayer",
        "phase": "Upkeep",
        "player": 0,
    }
    one, other = (body["effect"] for body in links(later["effect"]["effect"]))
    assert (one["target"], other["target"]) == (PARENT, {"type": "CostPaidObject"})
    for back in (one, other):
        assert (back["destination"], back["enters_under"]) == ("Battlefield", "You")
    assert exiled["effect"]["target"] == SELF


def test_the_saga_and_the_exiled_card_go_to_hand():
    exiled = {"type": "ExiledBySource"}
    home = {"origin": "Exile", "destination": "Hand", "target": exiled}
    assert _effects(_chain("The Aesir Escape Valhalla", "the exiled card to")) == [
        {"type": "Bounce", "target": SELF},
        {"type": "ChangeZoneAll", **home},
    ]


_ALL_EXILED = {"type": "ChangeZoneAll", "origin": "Exile"}
_EXILED_BY_IT = {"type": "ExiledBySource"}


@pytest.mark.parametrize(
    ("words", "first", "second"),
    [
        (
            "return ~ and the exiled card to the battlefield under your control.",
            {"type": "ChangeZone", "target": SELF, "enters_under": "You"},
            {**_ALL_EXILED, "target": _EXILED_BY_IT, "enters_under": "You"},
        ),
        (
            "return the exiled card and ~ to the battlefield under their owner's control.",
            {**_ALL_EXILED, "target": _EXILED_BY_IT},
            {"type": "ChangeZone", "target": SELF},
        ),
    ],
)
def test_each_of_two_is_named_in_either_place(words, first, second):
    """Phase's None is the owner's control (its type says so), "You" is yours."""
    there = {"destination": "Battlefield"}
    assert _said(words) == [{**first, **there}, {**second, **there}]


def test_the_sacrificed_card_goes_to_a_hand_too():
    paid = {"type": "CostPaidObject"}
    home = {"type": "ChangeZone", "destination": "Hand", "target": paid}
    words = "return ~ and the sacrificed card to their owners' hands."
    assert _said(words, sacrificed=True) == [{"type": "Bounce", "target": SELF}, home]
    assert _said(words) is None


@pytest.mark.parametrize(
    "now",
    [
        "return ~ and the exiled card to the battlefield.",
        "return ~ and the discarded card to their owner's hand.",
        "return ~ and the exiled cards to their owner's hand.",
        "return ~ and ~ to their owner's hand.",
        "return ~ and the exiled card to their owner's graveyard.",
    ],
)
def test_another_pair_is_left(now):
    assert _said("return ~ and the exiled card to their owner's hand.")
    assert _said(now) is None


def test_the_second_of_two_is_a_slot_of_the_first_ones_instruction():
    """As phase has it of "Return enchanted creature and ~ to their owners' hands"."""
    words = "return ~ and the exiled card to their owner's hand."
    read = sentence(ParseContext(), words)
    assert read is not None
    assert [clause.body.listed for clause in read.clauses] == [False, True]


def test_the_exiled_card_is_the_one_exiled_before_where_nothing_else_was_named():
    words = "return ~ and the exiled card to their owner's hand."
    another = Named(PARENT, frozenset({"creature", "permanent"}))
    assert _said(words)
    assert _said(words, last=another) is None
    assert _said(words, event=another) is None


def test_a_card_that_lies_elsewhere_goes_to_no_hand_beside_it():
    """Phase returns a card from a graveyard to a hand by another form than it does a
    permanent."""
    died = {"last": Named(PARENT, frozenset({"card"}))}
    both = "return ~ and that card to"
    assert _said(f"{both} the battlefield under their owners' control.", **died)
    assert _said(f"{both} their owners' hands.", **died) is None


def test_two_that_come_back_at_two_times_are_left():
    """Phase's two delayed triggers are one only where both wait for the same step."""
    theirs, _ours = _records("Rescue from the Underworld")
    other = copy.deepcopy(theirs)
    (_target, one, two, *_exiles) = links(other["abilities"][0])
    assert one["effect"]["condition"] == two["effect"]["condition"]
    two["effect"]["condition"] = {"type": "AtNextPhase", "phase": "End"}
    assert read_own_words(copy.deepcopy(other)) == other


# ── A Ring-bearer: a slot of our own ─────────────────────────────────────────


RING_BEARER = {"type": "IsRingBearer"}


def _yours(*properties: dict) -> dict:
    return _kind("Permanent", controller="You", properties=list(properties))


def test_the_ring_tempts_one_who_controls_no_ring_bearer():
    """Held to phase's own of the same words about another kind of permanent."""
    (trig,) = _records("Dúnedain Rangers")[1]["triggers"]
    here = {"type": "InZone", "zone": "Battlefield"}
    counted = _ref("ObjectCount", filter=_yours(RING_BEARER, here))
    asked = {"type": "QuantityComparison", "comparator": "EQ", "rhs": _fixed(0)}
    assert _slim(trig["condition"]) == {**asked, "lhs": counted}
    assert trig["execute"]["effect"] == {"type": "RingTemptsYou"}


def test_a_counter_goes_on_your_ring_bearer():
    """It is no target: phase's choice as it resolves, of one at most."""
    tempts, puts = _chain("Galadriel, Elven-Queen", "your Ring-bearer")[:2]
    assert tempts["effect"] == {"type": "RingTemptsYou"}
    assert _slim(puts["effect"]) == {
        "type": "PutCounter",
        "counter_type": "P1P1",
        "count": _fixed(1),
        "target": _yours(RING_BEARER),
    }
    assert puts["target_choice_timing"] == "Resolution"


# ── What an arm of phase's own sentences reads, held to phase ────────────────


@pytest.mark.parametrize(
    ("name", "begins"),
    [
        ("Thorn of Amethyst", "Noncreature spells cost"),
        ("Feroz's Ban", "Creature spells cost"),
        ("Aura of Silence", "Artifact and enchantment spells your opponents"),
    ],
)
def test_what_spells_cost_is_read_as_phase_does(name, begins):
    _reads_as_phase(name, begins)


@pytest.mark.parametrize(
    ("name", "has"),
    [
        ("Mutavault", "becomes a 2/2"),
        ("Faerie Conclave", "becomes a 2/1"),
        ("Mishra's Factory", "becomes a 2/2"),
        ("Gingerbrute", "except by creatures with haste"),
        ("Black Lotus", "mana of any one color"),
    ],
)
def test_an_ability_is_read_as_phase_does(name, has):
    [theirs] = [
        a
        for a in _records(name)[0]["abilities"]
        if has in str(a.get("description") or "")
    ]
    ours = of_an_ability(theirs["description"])
    assert ours is not None
    assert _slim(ours) == _slim(theirs)


@pytest.mark.parametrize("name", ["Spellgorger Weird", "Giant Badger"])
def test_a_trigger_is_read_as_phase_does(name):
    [theirs] = _records(name)[0]["triggers"]
    ours = of_a_trigger(theirs["description"])
    assert ours is not None
    assert _slim(ours) == _slim(theirs)


@pytest.mark.parametrize(
    "words",
    [
        "When ~ dies, draw a card.",
        "When ~ enters, you may draw a card.",
        "Whenever you cast your second spell each turn, draw a card.",
        "When ~ enters, target player draws a card.",
    ],
)
def test_a_trigger_whose_head_says_more_is_left(words):
    assert of_a_trigger(words) is None


def test_it_is_what_was_dealt_the_damage_and_not_its_source():
    """ "Whenever equipped creature is dealt damage, destroy it.": phase's word for that
    creature, where "it" is what the event is of."""
    (trig,) = (
        t for t in _records("Hot Soup")[0]["triggers"] if t["mode"] == "DamageReceived"
    )
    assert of_trigger(trig).it().node == trig["execute"]["effect"]["target"]
    assert trig["execute"]["effect"]["target"] == {"type": "EventTarget"}


# ── A token made by a card's name (CR 111.11) ────────────────────────────────


def _token_of(name: str, has: str) -> dict:
    [token] = [
        body["effect"]
        for body in _chain(name, has)
        if body["effect"]["type"] == "Token"
    ]
    return token


@pytest.mark.parametrize(
    ("maker", "token", "has"),
    [
        ("Ral and the Implicit Maze", "Spellgorger Weird", "Spellgorger Weird"),
        ("Greensleeves", "Giant Badger", "Giant Badger"),
        ("Mutable Explorer", "Mutavault", "Mutavault"),
        ("Arzakon", "Black Lotus", "Black Lotus"),
        ("Feroz, Ulgrotha's Warden", "Feroz's Ban", "Feroz's Ban"),
        ("Ginger, Queen of Sweets", "Gingerbrute", "Gingerbrute"),
    ],
)
def test_the_token_has_what_the_card_of_its_name_has(maker, token, has):
    """Held to phase's own record of the card the token is made after."""
    card, made = _records(token)[0], _token_of(maker, has)
    held = made["static_abilities"]
    given = [change for static in held for change in static["modifications"]]
    abilities = [x["definition"] for x in given if x["type"] == "GrantAbility"]
    triggers = [x["trigger"] for x in given if x["type"] == "GrantTrigger"]
    statics = [static for static in held if not static["modifications"]]
    assert _slim(abilities) == _slim(card["abilities"])
    assert _slim(triggers) == _slim(card["triggers"])
    assert _slim(statics) == _slim(card["static_abilities"])
    assert made["name"] == token
    sides = [(card[side] or _fixed(0))["value"] for side in ("power", "toughness")]
    assert [made[side]["value"] for side in ("power", "toughness")] == sides


@pytest.mark.parametrize(
    "note",
    [
        "It's every creature type.",
        "It's affected by summoning sickness.",
        "It's a {1}{G}{G} 2/2 Badger creature.",
        'It\'s a {1}{G}{G} Badger creature with "{T}: Add {G}."',
        'It\'s a {1}{G}{G} 2/2 Badger creature with "This token is a wonder."',
        'It\'s a copy of the card Giant Badger with "{T}: Add {G}."',
    ],
)
def test_a_note_that_does_not_tell_the_whole_token_is_left(note):
    words = "create a Giant Badger token."
    good = 'It\'s a {1}{G}{G} 2/2 Badger creature with "{T}: Add {G}."'
    front = "When this creature enters, create a Giant Badger"
    assert _said(words, printed=f"{front} token. ({good})")
    assert _said(words, printed=f"{front} token. ({note})") is None
    assert _said(words) is None


def test_a_token_called_after_its_own_type_is_the_rules():
    """A Mutagen is what the rules say it is (CR 111.10v), and no card's namesake."""
    made = _token_of("Zoo Escapees", "Mutagen")
    assert made["types"] == ["Artifact", "Mutagen"]
    assert not made.get("static_abilities")


# ── The parsers made once ────────────────────────────────────────────────────

#: A word no rule says, put into what the cards say.
NO_RULES_WORD = "zyxomma"
THE_CARDS = (
    "Aether Refinery",
    "Anthem of Rakdos",
    "Bewitching Leechcraft",
    "Dúnedain Rangers",
    "Glimpse the Cosmos",
    "Mutable Explorer",
    "Oath of Nissa",
    "Ochre Jelly",
    "Rescue from the Underworld",
    "The Aesir Escape Valhalla",
    "Tom, Bert, and William",
)


def _with_it_said(node: object) -> object:
    """``node`` whose every text has that word behind its first."""
    if isinstance(node, list):
        return [_with_it_said(held) for held in node]
    if not isinstance(node, dict):
        return node
    return {
        name: held.replace(" ", f" {NO_RULES_WORD} ", 1)
        if name in ("description", "oracle_text") and isinstance(held, str)
        else _with_it_said(held)
        for name, held in node.items()
    }


def test_no_cards_words_are_among_the_parsers_made_once():
    """``lit`` keeps the parser of each of the rules' own words, a closed few. A card's
    words kept there would grow with the cards read: what phase parked is looked for by
    a parser of its own (``as_it_stands``)."""
    plain = [_records(name)[0] for name in THE_CARDS]
    for rec in plain:
        read_own_words(copy.deepcopy(rec))
        read_own_words(_with_it_said(rec))
    again = set(oracle_nom._MADE)
    assert not [words for words in again if NO_RULES_WORD in words]
    for rec in plain:
        read_own_words(copy.deepcopy(rec))
    assert set(oracle_nom._MADE) == again


# ── Until phase reads them ───────────────────────────────────────────────────


def _left_as_words(node: object) -> list[str]:
    """What phase parked or left untold anywhere in ``node``."""
    if isinstance(node, list):
        return [words for held in node for words in _left_as_words(held)]
    if not isinstance(node, dict):
        return []
    below = [words for held in node.values() for words in _left_as_words(held)]
    parked_here = node.get("type") in ("Unimplemented", "Unrecognized")
    empty = node.get("modifications") == [] and node.get("mode") == "Continuous"
    return [json.dumps(node)] * (parked_here or empty) + below


# invariant: a canary on phase's own record
@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "has"),
    [
        ("Glimpse the Cosmos", '"modifications": []'),
        ("Anthem of Rakdos", "HandSize"),
        ("Oath of Nissa", "to cast planeswalker spells"),
        ("Requiem Monolith", "Unimplemented"),
        ("Suppression Ray", "tapped this way"),
        ("Holy Frazzle-Cannon", "each other creature you control that"),
        ("Tom, Bert, and William", "if they were a creature"),
        ("Izzet Generatorium", "replacement_structure"),
        ("Bewitching Leechcraft", "unparsed_replacement"),
        ("Ochre Jelly", "unparsed_condition"),
        ("Rescue from the Underworld", "the sacrificed card"),
        ("The Aesir Escape Valhalla", "the exiled card"),
        ("Greensleeves", "Create a Giant Badger token"),
    ],
)
def test_phase_still_leaves_the_line_canary(name, has):
    """RETIRE-READY when it fails: phase reads the line itself. Its form is laid beside
    ours, and the rule goes where the two are the same."""
    left = _left_as_words(_records(name)[0])
    assert any(has in words for words in left), f"RETIRE-READY — {name}"


# invariant: a canary on phase's own record
@pytest.mark.retirement_canary
def test_phase_still_drops_what_the_damage_waits_for_canary():
    """RETIRE-READY when it fails: phase has the condition of the replacement, and the
    line for it in ``WRITES_OVER`` goes."""
    [more] = _records("Aether Revolt")[0]["replacements"]
    assert more.get("condition") is None, "RETIRE-READY"


# invariant: a canary on phase's own record
@pytest.mark.retirement_canary
def test_phase_still_makes_the_named_token_without_its_abilities_canary():
    """RETIRE-READY when it fails: phase gives a token made by a card's name what that
    card has, and the line for it in ``WRITES_OVER`` goes."""
    chain = _chain("Mutable Explorer", "Mutavault", was=True)
    assert "static_abilities" not in chain[0]["effect"], "RETIRE-READY"
