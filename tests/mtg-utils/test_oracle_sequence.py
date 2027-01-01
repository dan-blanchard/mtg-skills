"""The joints of a sentence (``_card_ir.oracle.oracle_effect.sequence``): what is done
instead of the instruction before it, what is done otherwise, and what is done unless
somebody does something else."""

from __future__ import annotations

import json

import pytest

from mtg_utils._card_ir.oracle import read_own_words
from mtg_utils._card_ir.oracle.context import SELF, Named, ParseContext
from mtg_utils._card_ir.oracle.oracle_effect.sequence import sentence
from mtg_utils.testkit import test_phase_records

PARENT = {"type": "ParentTarget"}
CREATURE = {
    "type": "Typed",
    "type_filters": ["Creature"],
    "controller": None,
    "properties": [],
}


def fixed(n: int) -> dict:
    return {"type": "Fixed", "value": n}


def damage(n: int, target: dict = CREATURE, **held) -> dict:
    return {"type": "DealDamage", "amount": fixed(n), "target": target, **held}


def after(first: dict, words: str, *, in_front: str, **on_the_first) -> dict:
    """A spell of two sentences: phase typed the one ``in_front`` as ``first`` and
    parked ``words``."""
    parked = {
        "kind": "Spell",
        "effect": {"type": "Unimplemented", "name": "x", "description": words},
        "sub_ability": None,
        "sub_link": "SequentialSibling",
    }
    head = {"kind": "Spell", "effect": first, "sub_ability": parked, **on_the_first}
    text = f"{in_front} {words}."
    return {
        "name": "X",
        "oracle_text": text,
        "abilities": [{**head, "description": text}],
    }


def second(rec: dict) -> dict:
    return read_own_words(rec)["abilities"][0]["sub_ability"]


def bodies(node: object):
    if isinstance(node, list):
        for held in node:
            yield from bodies(held)
    elif isinstance(node, dict):
        if isinstance(node.get("effect"), dict):
            yield node
        for held in node.values():
            yield from bodies(held)


# ── Instead of the instruction before ────────────────────────────────────────

BOLT = "~ deals 3 damage to target creature."


def of_the_target(**held) -> dict:
    return {
        "type": "ConditionInstead",
        "inner": {
            "type": "TargetMatchesFilter",
            "filter": {**CREATURE, "type_filters": [], **held},
            "use_lki": False,
        },
    }


@pytest.mark.parametrize(
    ("name", "effect", "asked"),
    [
        (
            "Bring Low",
            damage(5, PARENT),
            [
                {
                    "type": "Counters",
                    "counters": {"type": "OfType", "data": "P1P1"},
                    "comparator": "GE",
                    "count": fixed(1),
                }
            ],
        ),
        (
            "Éowyn, Lady of Rohan",
            ["FirstStrike", "Vigilance"],
            [{"type": "HasAttachment", "kind": "Equipment"}],
        ),
        (
            "Urdnan, Dromoka Warrior",
            ["DoubleStrike"],
            [
                {
                    "type": "Counters",
                    "counters": {"type": "OfType", "data": "P1P1"},
                    "comparator": "GE",
                    "count": fixed(2),
                }
            ],
        ),
    ],
)
def test_what_is_done_instead_hangs_on_what_it_replaces(name, effect, asked):
    """An "instead" is done in the place of the instruction before it (CR 614.1a), as
    phase writes Burning Hands."""
    made = [
        body
        for rec in test_phase_records(name)
        for body in bodies(read_own_words(rec))
        if (body.get("condition") or {}).get("type") == "ConditionInstead"
    ]
    (body,) = made
    inner = body["condition"]["inner"]
    assert inner["type"] == "TargetMatchesFilter"
    assert inner["filter"]["properties"] == asked
    assert body.get("sub_link") is None  # it belongs to the instruction it replaces
    if isinstance(effect, dict):
        assert body["effect"] == effect
        return
    (static,) = body["effect"]["static_abilities"]
    assert static["affected"] == PARENT
    assert [m["keyword"] for m in static["modifications"]] == effect
    assert body["duration"] == "UntilEndOfTurn"


@pytest.mark.parametrize(
    ("name", "amount", "kinds"),
    [
        ("Lithomantic Barrage", fixed(5), [[], []]),
        (
            "Light Up the Night",
            {
                "type": "Offset",
                "inner": {"type": "Ref", "qty": {"type": "Variable", "name": "X"}},
                "offset": 1,
            },
            [["Creature"], ["Planeswalker"]],
        ),
    ],
)
def test_the_damage_said_again_is_dealt_to_the_same_target(name, amount, kinds):
    """ "It deals 5 damage instead if that target is white and/or blue": no word says to
    whom, and any one of the two is enough."""
    rec = next(r for r in test_phase_records(name) if "instead" in r["oracle_text"])
    body = second({**rec, "abilities": [rec["abilities"][0]]})
    assert body["effect"] == {"type": "DealDamage", "amount": amount, "target": PARENT}
    inner = body["condition"]["inner"]
    assert inner["filter"]["type"] == "Or"
    assert [kind["type_filters"] for kind in inner["filter"]["filters"]] == kinds
    colors = [kind["properties"] for kind in inner["filter"]["filters"]]
    white, blue = ({"type": "HasColor", "color": c} for c in ("White", "Blue"))
    assert colors == ([[white], [blue]] if kinds == [[], []] else [[], []])


# invariant: phase's own form, which ours is laid beside
@pytest.mark.parametrize("name", ["Burning Hands", "Dragon's Fire", "Nasty End"])
def test_phase_writes_an_instead_so(name):
    held = [b for r in test_phase_records(name) for b in bodies(r)]
    (body,) = [
        b for b in held if (b.get("condition") or {}).get("type") == "ConditionInstead"
    ]
    assert body.get("sub_link") is None


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("If that creature is white, ~ deals 5 damage to it instead", True),
        ("If that creature is white, instead ~ deals 5 damage to it", True),
        ("~ deals 5 damage to that creature instead if it's white", False),
        ("~ deals 5 damage to that creature instead if that creature is white", True),
        ("It deals 5 damage instead if that creature is white", True),
        # no "instead": the target is dealt damage twice
        ("It deals 5 damage if that creature is white", False),
        # what the "instead" is under is not said, or is said twice
        ("~ deals 5 damage to that creature instead", False),
        (
            "If that creature is white, ~ deals 5 damage to it instead if you control a Bear",
            False,
        ),
        ("If that creature is white, instead ~ deals 5 damage to it instead", False),
        # "if you do" asks after the instruction it would take the place of
        ("If you do, ~ deals 5 damage to that creature instead", False),
        # an event in the place of another: a replacement effect, no instruction
        ("If that creature would die this turn, exile it instead", False),
        ("If that creature is white, ~ deals 5 damage to it instead of 3", False),
        # a condition nobody reads
        ("If that creature is a good friend, ~ deals 5 damage to it instead", False),
        # a kind the target was not called by
        ("If that land is white, ~ deals 5 damage to it instead", False),
    ],
)
def test_one_word_away_from_an_instead(words, read):
    rec = after(damage(3), words, in_front=BOLT)
    white = [{"type": "HasColor", "color": "White"}]
    if not read:
        assert read_own_words(rec) is rec
        return
    body = second(rec)
    assert body["effect"] == damage(5, PARENT)
    assert body["condition"] == of_the_target(properties=white)


# invariant: a refusal; our parser left this sentence on the base too
def test_a_bite_names_two_creatures():
    """Behind "it deals damage to that creature" stand the one that bit and the one that
    was bitten: "that creature" is not told."""
    words = "If that creature is white, ~ deals 5 damage to it instead"
    front = "Target creature you control deals 3 damage to target creature."
    rec = after(damage(3, damage_source="Target"), words, in_front=front)
    assert read_own_words(rec) is rec


def test_an_instead_takes_the_place_of_one_instruction():
    """Of two in front, the one it says again; where it says neither, it is not told."""
    front = "Draw a card and ~ deals 3 damage to target creature."
    hit = {"kind": "Spell", "effect": damage(3), "sub_ability": None}
    for words, read in (
        ("If that creature is white, ~ deals 5 damage to it instead", True),
        ("If that creature is white, destroy it instead", False),
    ):
        rec = after({"type": "Draw", "count": fixed(1)}, words, in_front=front)
        (head,) = rec["abilities"]
        head["sub_ability"] = {**hit, "sub_ability": head["sub_ability"]}
        done = read_own_words(rec)
        assert (done is not rec) is read
        if read:
            last = done["abilities"][0]["sub_ability"]["sub_ability"]
            assert last["effect"] == damage(5, PARENT)


# invariant: a refusal; our parser left this sentence on the base too
def test_an_instead_of_a_conditional_instruction_is_left():
    """Whether the second is done where the first was not is another question."""
    words = "If that creature is white, ~ deals 5 damage to it instead"
    rec = after(damage(3), words, in_front=BOLT, condition={"type": "IsYourTurn"})
    assert read_own_words(rec) is rec


# invariant: a canary on phase's records, the same on the base
@pytest.mark.retirement_canary
@pytest.mark.parametrize("name", ["Bring Low", "Lithomantic Barrage"])
def test_parked_instead_canary(name):
    """Fails once phase types the sentence: close the row ``instead-of-one-before`` of
    ``our-parser-rules.tsv`` and look at the arm again."""
    assert "Unimplemented" in json.dumps(test_phase_records(name))


# ── Otherwise ────────────────────────────────────────────────────────────────


def the_one_with_an_else(name: str) -> dict:
    (body,) = [
        body
        for rec in test_phase_records(name)
        for body in bodies(read_own_words(rec))
        if body.get("else_ability")
    ]
    return body


def done(body: dict | None) -> list[str]:
    out = []
    while body:
        out.append(body["effect"]["type"])
        body = body.get("sub_ability")
    return out


@pytest.mark.parametrize(
    ("name", "asked", "if_so", "if_not"),
    [
        (
            "Portent Tracker",
            {"type": "ProtectorMatches", "controller": "Opponent"},
            ["RemoveCounter"],
            ["PutCounter"],
        ),
        (
            "Etched Host Doombringer",
            {"type": "ProtectorMatches", "controller": "Opponent"},
            ["RemoveCounter"],
            ["PutCounter"],
        ),
    ],
)
def test_an_otherwise_is_what_is_done_where_the_condition_fails(
    name, asked, if_so, if_not
):
    """phase has the two instructions one behind the other, as if both were done, and
    "it" of the second as the card itself: the battle is the target of both."""
    body = the_one_with_an_else(name)
    assert body["condition"]["type"] == "TargetMatchesFilter"
    assert body["condition"]["filter"]["properties"] == [asked]
    assert done(body) == if_so
    assert done(body["else_ability"]) == if_not
    assert (
        body["effect"]["target"] == body["else_ability"]["effect"]["target"] == PARENT
    )


def test_both_instructions_of_the_first_half_are_under_the_condition():
    """Bounty of the Luxa: a counter and a card, or else mana. In the form of phase's own
    change for this card (its request #12774)."""
    body = the_one_with_an_else("Bounty of the Luxa")
    assert body["condition"] == {
        "type": "QuantityCheck",
        "lhs": {"type": "Ref", "qty": {"type": "PreviousEffectAmount"}},
        "comparator": "EQ",
        "rhs": fixed(0),
    }
    assert done(body) == ["PutCounter", "Draw"]
    assert done(body["else_ability"]) == ["Mana"]


# invariant: phase's own form, which ours is laid beside
@pytest.mark.parametrize("name", ["Archdruid's Charm", "Bogardan Phoenix"])
def test_phase_writes_an_otherwise_so(name):
    held = [b for r in test_phase_records(name) for b in bodies(r)]
    (body,) = [b for b in held if b.get("else_ability")]
    assert body["condition"]
    assert body["else_ability"].get("sub_link") is None


# invariant: a refusal; these stay parked as the base left them
@pytest.mark.parametrize(
    "name",
    [
        # phase has no property for "dealt noncombat damage this turn"
        "Grisly Sigil",
        # "you may" and a condition: "otherwise" is said of either
        "Matter Reshaper",
        # the coin's flip is asked of the instruction before
        "Plasma Caster",
    ],
)
def test_an_otherwise_behind_a_condition_nobody_reads_stays(name):
    for rec in test_phase_records(name):
        assert "Otherwise" in rec["oracle_text"]
        assert json.dumps(bodies_parked(rec)) == json.dumps(
            bodies_parked(read_own_words(rec))
        )


def bodies_parked(rec: dict) -> list[dict]:
    return [b for b in bodies(rec) if b["effect"]["type"] == "Unimplemented"]


def with_otherwise(first: dict, second_: dict, words: str) -> dict:
    """A spell on a target: phase typed both halves and parked the word between."""
    held: dict = {"kind": "Spell", "sub_ability": None}
    parked = {"type": "Unimplemented", "name": "otherwise", "description": "Otherwise"}
    last = {**held, "effect": second_}
    middle = {**held, "effect": parked, "sub_ability": last}
    one = {**held, "effect": first, "sub_ability": middle}
    one["sub_link"] = "SequentialSibling"
    aim = {"type": "TargetOnly", "target": CREATURE}
    text = f"Choose target creature. {words}"
    head = {**held, "effect": aim, "sub_ability": one, "description": text}
    return {"name": "X", "oracle_text": text, "abilities": [head]}


GAIN = {"type": "GainLife", "amount": fixed(1)}
DRAW = {"type": "Draw", "count": fixed(1), "target": {"type": "Controller"}}
TO_IT = damage(3, PARENT)


@pytest.mark.parametrize(
    ("said", "removed", "read"),
    [
        ("three or more charge counters", "charge", True),
        ("three or more counters", "charge", True),
        ("no counters", None, True),
        # another kind than the instruction before took, or it told none
        ("three or more +1/+1 counters", "charge", False),
        ("no charge counters", None, False),
    ],
)
def test_how_many_counters_were_removed_is_asked_of_their_kind(said, removed, read):
    took = {"type": "RemoveCounter", "counter_type": removed, "target": CREATURE}
    ctx = ParseContext().having_done({"effect": took})
    asked = sentence(ctx, f"If {said} were removed this way, draw a card.")
    assert (asked is not None) == read


@pytest.mark.parametrize(
    ("words", "first", "second_", "read"),
    [
        (
            "If it's white, ~ deals 3 damage to it. Otherwise, you gain 1 life.",
            TO_IT,
            GAIN,
            True,
        ),
        # the amount phase has is not the one the words say
        (
            "If it's white, ~ deals 2 damage to it. Otherwise, you gain 1 life.",
            TO_IT,
            GAIN,
            False,
        ),
        (
            "If it's white, ~ deals 3 damage to it. Otherwise, you gain 2 life.",
            TO_IT,
            GAIN,
            False,
        ),
        # an instruction phase left out
        (
            "If it's white, ~ deals 3 damage to it. Otherwise, you gain 1 life and draw a card.",
            TO_IT,
            GAIN,
            False,
        ),
        # nothing that could fail
        ("~ deals 3 damage to it. Otherwise, you gain 1 life.", TO_IT, GAIN, False),
        # a condition nobody reads, on either half
        (
            "If it's a good friend, ~ deals 3 damage to it. Otherwise, you gain 1 life.",
            TO_IT,
            GAIN,
            False,
        ),
        (
            "If it's white, ~ deals 3 damage to it. Otherwise, you gain 1 life if it's red.",
            TO_IT,
            GAIN,
            False,
        ),
        # a "may" phase's body does not hold, on either half
        (
            "If it's white, you may have ~ deal 3 damage to it. Otherwise, you gain 1 life.",
            TO_IT,
            GAIN,
            False,
        ),
        (
            "If it's white, ~ deals 3 damage to it. Otherwise, you may draw a card.",
            TO_IT,
            DRAW,
            False,
        ),
        # a first half that takes another instruction's place
        (
            "If it's white, instead ~ deals 3 damage to it. Otherwise, you gain 1 life.",
            TO_IT,
            GAIN,
            False,
        ),
    ],
)
def test_the_two_halves_are_read_as_phase_has_them_or_stay(words, first, second_, read):
    body = second(with_otherwise(first, second_, words))
    if not read:
        assert "else_ability" not in body
        assert body.get("condition") is None
        assert done(body)[1] == "Unimplemented"
        return
    assert body["condition"]["type"] == "TargetMatchesFilter"
    assert (done(body), done(body["else_ability"])) == (["DealDamage"], ["GainLife"])


def test_a_later_sentence_is_done_behind_either_half():
    """As phase has it for Wedding Announcement ("... draw a card. Otherwise, create
    ... Then transform ..."): behind the one half and behind the other."""
    (rec,) = [r for r in test_phase_records("Wedding Announcement") if r["triggers"]]
    (typed,) = [b for b in bodies(rec["triggers"]) if b.get("else_ability")]
    assert done(typed)[1:] == done(typed["else_ability"])[1:] == ["Transform"]

    words = "If it's white, ~ deals 3 damage to it. Otherwise, you gain 1 life."
    rec = with_otherwise(TO_IT, GAIN, f"{words} Draw a card.")
    draw = {"type": "Draw", "count": fixed(1), "target": YOU}
    later = {"kind": "Spell", "effect": draw, "sub_ability": None}
    later["sub_link"] = "SequentialSibling"
    parked = rec["abilities"][0]["sub_ability"]["sub_ability"]
    parked["sub_ability"]["sub_ability"] = later
    body = second(rec)
    assert done(body) == ["DealDamage", "Draw"]
    assert done(body["else_ability"]) == ["GainLife", "Draw"]


# ── Unless somebody does something else ──────────────────────────────────────

YOU = {"type": "Controller"}
ITS_CONTROLLER = {"type": "ParentTargetController"}
GREATEST_POWER = {
    "type": "Ref",
    "qty": {
        "type": "PropertyAggregate",
        "function": "Max",
        "property": "Power",
        "source": {"type": "Objects", "filter": {**CREATURE, "controller": "You"}},
    },
}
HIS_POWER = {"type": "Ref", "qty": {"type": "Power", "scope": {"type": "Source"}}}


def paid(rec: dict) -> list[tuple[str, dict]]:
    """Each instruction or trigger of ``rec`` a player may do something against."""
    found = []
    for node in nodes(rec):
        if node.get("unless_pay"):
            of = node.get("execute") or node
            found.append((of["effect"]["type"], node["unless_pay"]))
    return found


def nodes(node: object):
    held = node if isinstance(node, list) else []
    if isinstance(node, dict):
        yield node
        held = list(node.values())
    for one in held:
        yield from nodes(one)


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.parametrize(
    ("name", "effect", "payer", "cost"),
    [
        # "counter up to one target spell unless its controller pays mana equal to the
        # greatest power among creatures you control"
        (
            "Repulsive Mutation",
            "Counter",
            ITS_CONTROLLER,
            {"type": "ManaDynamic", "quantity": GREATEST_POWER},
        ),
        # "destroy target permanent unless its controller has Combustion Man deal damage
        # to them equal to his power": that permanent's controller, not the card's
        (
            "Combustion Man",
            "Destroy",
            ITS_CONTROLLER,
            {
                "type": "EffectCost",
                "effect": {
                    "type": "DealDamage",
                    "amount": HIS_POWER,
                    "target": {"type": "Player"},
                },
            },
        ),
        # "you lose 1 life unless you sacrifice this creature"
        (
            "Withercrown",
            "LoseLife",
            YOU,
            {"type": "Sacrifice", "target": SELF, "count": 1},
        ),
    ],
)
def test_what_a_player_may_do_against_it_stands_with_who_may(name, effect, payer, cost):
    (rec,) = test_phase_records(name)
    said = [(effect, {"cost": cost, "payer": payer})]
    assert paid(rec) == (said if name == "Combustion Man" else [])  # since v0.155.0
    assert paid(read_own_words(rec)) == said


@pytest.mark.parametrize(
    ("name", "asked"),
    [
        # "discard a card unless this spell was cast using teamwork"
        ("Timeline Inquiry", {"type": "AdditionalCostPaid", "origin": "Teamwork"}),
        # "discard a card unless her additional cost was paid"
        ("Katara, Seeking Revenge", {"type": "AdditionalCostPaid"}),
    ],
)
def test_a_discard_unless_the_card_was_paid_more_for(name, asked):
    (rec,) = test_phase_records(name)
    (discard,) = [
        body
        for body in bodies(read_own_words(rec))
        if body["effect"]["type"] == "Discard"
    ]
    assert discard["condition"] == {"type": "Not", "condition": asked}
    assert discard["effect"]["count"] == fixed(1)


# invariant: a refusal; our parser left these sentences on the base too
@pytest.mark.parametrize(
    "words",
    [
        # what is done against it is not told, or has no form of phase's
        "Discard a card unless you waterbend {2}.",
        "Discard a card unless that land had a nonbasic land type.",
        "Counter target spell unless its controller pays {X}.",
        "Destroy target creature unless its controller pays {U/R}.",
        # who it is, is not told
        "Draw a card unless an opponent pays {1}.",
        "Destroy target creature unless they pay {1}.",
        "Draw a card unless its controller pays {1}.",
        "Return target creature to its owner's hand unless that land's controller pays {1}.",
        # nobody sacrifices what another player controls
        "Destroy target creature unless you sacrifice it.",
        # of which of the two it is said is not told
        "Draw a card and you lose 1 life unless you pay {1}.",
        "Draw a card or discard a card unless you pay {1}.",
        # nor, behind an "if", whether the payment spares the first of them too
        "If you control a creature, draw a card, then discard a card unless you pay {1}.",
        # the damage of the other way out is dealt to somebody else, or by another
        "Destroy target creature unless its controller has ~ deal 2 damage to you.",
        "Destroy target creature unless its controller has it deal 2 damage to them.",
    ],
)
def test_an_unless_that_does_not_tell_who_or_what_is_refused(words):
    assert sentence(ParseContext(), words) is None


def test_who_may_is_the_player_the_words_name():
    def payer(words: str, **named) -> dict:
        read = sentence(ParseContext(**named), words)
        assert read is not None, words
        return (read.clauses[-1].body.unless_pay or {})["payer"]

    they = {"type": "TriggeringPlayer"}
    assert payer("Draw a card unless that player pays {1}.", player=they) == they
    assert payer("Draw a card unless they pay {1}{U}.", player=they) == they
    assert payer("Draw a card unless you pay {1}.", player=they) == YOU
    itself = Named(SELF)
    of_the_target = "Destroy target creature unless its controller pays {1}."
    assert payer(of_the_target, event=itself) == ITS_CONTROLLER
    opponent = payer("Draw a card unless target opponent has ~ deal 3 damage to them.")
    assert opponent["controller"] == "Opponent"


@pytest.mark.parametrize(
    "words",
    [
        "If you control a creature, discard a card unless you pay {1}.",
        "Draw a card, then discard a card unless you pay {1}.",
        "If you control a creature, draw a card, then discard a card.",
    ],
)
def test_the_sentence_beside_a_refused_one_is_read(words):
    assert sentence(ParseContext(), words) is not None


@pytest.mark.parametrize("seen", [{"type": "TriggeringSource"}, SELF])
def test_its_controller_is_the_targets_alone(seen):
    """Phase's payer names the controller of what the instruction targets. "Whenever a
    creature attacks, draw a card unless its controller pays {1}": phase says the
    attacker's controller by the same word (Kazuul, Tyrant of the Cliffs), and which of
    the two "its" is this rule does not tell."""
    ctx = ParseContext(event=Named(seen))
    assert sentence(ctx, "Draw a card unless its controller pays {1}.") is None
    assert sentence(ctx, "Draw a card unless you pay {1}.") is not None


def when_it_attacks(words: str, **on_the_trigger) -> dict:
    parked = {"type": "Unimplemented", "name": "x", "description": words}
    body = {"kind": "Spell", "effect": parked, "sub_ability": None}
    text = f"Whenever ~ attacks, {words}."
    trig = {"mode": "Attacks", "execute": body, "valid_card": SELF, "description": text}
    return {"name": "X", "oracle_text": text, "triggers": [{**trig, **on_the_trigger}]}


@pytest.mark.parametrize(
    ("words", "on_the_trigger"),
    [
        # phase has it on the trigger of one instruction
        ("you lose 2 life unless you pay {1}", True),
        # on the instruction where there is another, or where its target names the payer
        ("draw a card, then you lose 2 life unless you pay {1}", False),
        ("destroy target creature unless its controller pays {1}", False),
    ],
)
def test_where_phase_keeps_what_a_player_may_do(words, on_the_trigger):
    (trig,) = read_own_words(when_it_attacks(words))["triggers"]
    held = [bool(body.get("unless_pay")) for body in bodies(trig["execute"])]
    assert bool(trig.get("unless_pay")) == on_the_trigger
    assert sum(held) == (not on_the_trigger)


# invariant: a refusal; the base laid no payment over phase's
def test_a_payment_phase_kept_beside_other_words_is_left():
    """What phase has on the trigger is not what the words say: nothing is laid over
    it."""
    other = {"cost": {"type": "Tap"}, "payer": YOU}
    rec = when_it_attacks("you lose 2 life unless you pay {1}", unless_pay=other)
    assert read_own_words(rec) is rec


# invariant: a canary on phase's records, the same on the base
@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    "name",
    [
        "Katara, Seeking Revenge",
        "Repulsive Mutation",
        "Timeline Inquiry",
        "Withercrown",
    ],
)
def test_parked_unless_canary(name):
    """Fails once phase reads the sentence itself."""
    names = {n.get("name") for rec in test_phase_records(name) for n in nodes(rec)}
    assert names & {"Unsupported unless clause", "unless_payment"}
