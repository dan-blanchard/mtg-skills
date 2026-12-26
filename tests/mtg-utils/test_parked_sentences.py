"""``_card_ir.parked_sentences``: a sentence phase parks, typed on the raw face
record before strict load. Each canary fails once phase types the sentence itself."""

from __future__ import annotations

import json

import pytest

from mtg_utils._analysis.links.boost_impact import boosted
from mtg_utils._analysis.links.deaths import card_death_links
from mtg_utils._analysis.links.draw_impact import (
    _others_that_fit,
    cards_gained,
    cards_kept,
)
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BRAWL, LIMITED, bodies, impact
from mtg_utils._analysis.links.life_impact import life_moved
from mtg_utils._analysis.links.lock_impact import creatures_locked
from mtg_utils._analysis.links.mill_impact import cards_milled
from mtg_utils._card_ir.parked_sentences import correct_parked_sentences
from mtg_utils.testkit import (
    test_card,
    test_card_ir,
    test_phase_records,
    test_signals,
)

ENCHANTED = {"type": "EnchantedBy"}


def _typed(types: list, properties: list, controller: str | None = None) -> dict:
    return {
        "type": "Typed",
        "type_filters": types,
        "controller": controller,
        "properties": properties,
    }


def _fixed(count: int) -> dict:
    return {"type": "Fixed", "value": count}


def _spent(metric: dict, comparator: str, count: int) -> dict:
    """A guard on how the mana an activation spent was made up."""
    qty = {"type": "ManaSpentToCast", "scope": "ResolvingActivation", "metric": metric}
    return {
        "type": "QuantityCheck",
        "lhs": {"type": "Ref", "qty": qty},
        "comparator": comparator,
        "rhs": _fixed(count),
    }


def _aimed(*colors: str) -> dict:
    filters = [_typed([], [{"type": "HasColor", "color": c}]) for c in colors]
    return {
        "type": "TargetMatchesFilter",
        "filter": {"type": "Or", "filters": filters},
        "use_lki": False,
    }


def _counters(count: int) -> dict:
    return {
        "type": "PutCounter",
        "counter_type": "P1P1",
        "count": _fixed(count),
        "target": {"type": "SelfRef"},
    }


def _nodes(value: object, tag: str) -> list[dict]:
    """Each dict of ``type`` ``tag`` in a record, in order."""
    if isinstance(value, list):
        return [n for v in value for n in _nodes(v, tag)]
    if not isinstance(value, dict):
        return []
    own = [value] if value.get("type") == tag else []
    return own + [n for v in value.values() for n in _nodes(v, tag)]


def _bodies(value: object) -> list[dict]:
    """Each ability body (a dict with an ``effect``) in a record, in order."""
    if isinstance(value, list):
        return [n for v in value for n in _bodies(v)]
    if not isinstance(value, dict):
        return []
    own = [value] if isinstance(value.get("effect"), dict) else []
    return own + [n for v in value.values() for n in _bodies(v)]


def _parked(rec: dict) -> list[str]:
    return [str(n.get("name")) for n in _nodes(rec, "Unimplemented")]


def _both(name: str, label: str) -> tuple[dict, dict]:
    """``name``'s face as phase writes it (still parked under ``label``) and typed."""
    rec = next(r for r in test_phase_records(name) if label in _parked(r))
    before = json.dumps(rec)
    after = correct_parked_sentences(rec)
    assert json.dumps(rec) == before  # the input is untouched
    return rec, after


def _keys(name: str) -> set[str]:
    return {s.key for s in test_signals(name)}


def _retire(name: str, row: str) -> str:
    return (
        f"parked_sentences {row}: RETIRE-READY — phase types {name}'s sentence. "
        "Delete the row, its clause_grammar reader and this canary."
    )


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "effect", "inner"),
    [
        (
            "Lithomantic Barrage",
            {
                "type": "DealDamage",
                "amount": _fixed(5),
                "target": {"type": "ParentTarget"},
            },
            _aimed("White", "Blue"),
        ),
    ],
)
def test_parked_instead_canary(name, effect, inner):
    """An "instead" sentence (CR 614.1a) is phase's own ``ConditionInstead`` on the
    instruction that replaces the one before it (Burning Hands)."""
    labels = [x for r in test_phase_records(name) for x in _parked(r)]
    assert "instead_condition" in labels, (
        f"parked_sentences instead: RETIRE-READY — phase types {name}'s sentence. "
        "Drop this card's pin; delete the row when no pin is left."
    )
    _rec, after = _both(name, "instead_condition")
    assert "instead_condition" not in _parked(after)
    (body,) = [
        b
        for b in _bodies(after)
        if (b.get("condition") or {}).get("type") == "ConditionInstead"
    ]
    assert body["effect"] == effect
    assert body["condition"]["inner"] == inner


# invariant: a guard the reader does not know, and an "Otherwise," (the shared walk
# reads that arm: ``reads.exclusive_arms``), are left as phase writes them
def test_a_sentence_no_row_reads_stays_parked():
    (rec,) = test_phase_records("Grisly Sigil")
    assert correct_parked_sentences(rec) is rec


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "controller"), [("Dog Umbra", "Opponent"), ("Bonds of Faith", None)]
)
def test_two_armed_aura_static_canary(name, controller):
    (rec,) = test_phase_records(name)
    assert len(rec["static_abilities"]) == 1, _retire(name, "two-armed static")
    after = correct_parked_sentences(rec)["static_abilities"]
    assert [s["mode"] for s in after] == ["Continuous", "CantAttack", "CantBlock"]
    kept, *locks = after
    for static in locks:
        assert static["affected"] == _typed(["Creature"], [ENCHANTED], controller)
    if name == "Dog Umbra":  # umbra armor, the Aura's own, is your creature's arm
        assert kept["condition"]["type"] == "Not"
        assert [s["condition"] for s in locks] == [None, None]
    else:  # phase's form for "as long as it's a Vampire. Otherwise" (Gift of Fangs)
        human = {
            "type": "RecipientMatchesFilter",
            "filter": _typed([{"Subtype": "Human"}], []),
        }
        assert kept["affected"] == _typed(["Creature"], [ENCHANTED])
        assert kept["condition"] == human
        assert [s["condition"] for s in locks] == [
            {"type": "Not", "condition": human}
        ] * 2


@pytest.mark.retirement_canary
def test_lock_beside_a_parked_grant_canary():
    """Hold for Ransom locks as Pacifism does; its granted ability, which its
    controller answers for, stays parked and is no sacrifice of yours."""
    labels = _parked(test_phase_records("Hold for Ransom")[0])
    assert labels == ["granter_reference_unreached"], _retire("Hold for Ransom", "lock")
    _rec, after = _both("Hold for Ransom", "granter_reference_unreached")
    modes = [s["mode"] for s in after["static_abilities"]]
    assert modes == ["CantAttack", "CantBlock"]
    assert _keys("Hold for Ransom") >= {"pacify_makers"}
    assert "sacrifice_outlets" not in _keys("Hold for Ransom")
    ransom, pacifism = (
        creatures_locked(test_card(n), LIMITED)
        for n in ("Hold for Ransom", "Pacifism")
        if test_card_ir(n)
    )
    assert ransom.attack == pacifism.attack > 0.7
    assert ransom.block == pacifism.block > 0.7
    assert impact(test_card("Hold for Ransom"), LIMITED, "yours")[0] == 0


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "target"),
    [
        ("Psychic Pickpocket", _typed(["Permanent", {"Non": "Land"}], [])),
        ("Obscura Interceptor", {"type": "StackSpell"}),
    ],
)
def test_parked_reflexive_return_canary(name, target):
    """ "When it connives this way" is a reflexive trigger (CR 603.12), which phase
    types as a ``WhenYouDo`` sentence (Dream Eater)."""
    labels = _parked(test_phase_records(name)[0])
    assert "unrecognized_clause_head" in labels, _retire(name, "connive")
    _rec, after = _both(name, "unrecognized_clause_head")
    (body,) = [b for b in _bodies(after) if b["effect"]["type"] == "Bounce"]
    assert body["condition"] == {"type": "WhenYouDo"}
    assert body["multi_target"]["min"] == 0
    assert body["effect"]["target"] == target


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "effects", "aimed"),
    [
        ("Tangled Skyline", ["GainLife", "Incubate"], {}),
        (
            "Krydle of Baldur's Gate",
            ["LoseLife", "Mill", "GainLife", "Scry"],
            {
                "LoseLife": {"type": "TriggeringPlayer"},
                "Mill": {"type": "TriggeringPlayer"},
            },
        ),
        (
            "Absolving Lammasu",
            ["GainLife", "Suspect"],
            {"Suspect": _typed(["Creature"], [], "Opponent")},
        ),
    ],
)
def test_joined_instructions_canary(name, effects, aimed):
    labels = _parked(test_phase_records(name)[0])
    assert "unparsed_verb_arguments" in labels, _retire(name, "joined instructions")
    _rec, after = _both(name, "unparsed_verb_arguments")
    typed = [b["effect"]["type"] for b in _bodies(after)]
    assert "|".join(effects) in "|".join(typed)
    for effect, target in aimed.items():
        (body,) = [b for b in _bodies(after) if b["effect"]["type"] == effect]
        assert body["effect"]["target"] == target


def test_a_joined_life_gain_reads_as_life():
    """Tangled Skyline's 5 life, as often as an enchantment that costs five is cast."""
    test_card_ir("Tangled Skyline")
    assert 2.8 < life_moved(test_card("Tangled Skyline"), LIMITED).yours < 3.6


@pytest.mark.retirement_canary
def test_mill_before_a_pump_canary():
    (rec,) = test_phase_records("Stubborn Burrowfiend")
    assert not _nodes(rec, "Mill"), _retire("Stubborn Burrowfiend", "mill")
    (trigger,) = [
        t["execute"]
        for t in correct_parked_sentences(rec)["triggers"]
        if t["mode"] == "BecomesSaddled"
    ]
    assert trigger["effect"]["type"] == "Mill"
    assert trigger["effect"]["count"] == {"type": "Fixed", "value": 2}
    assert trigger["sub_ability"]["effect"]["target"] == {"type": "SelfRef"}
    test_card_ir("Stubborn Burrowfiend")
    # saddled .26 to .3 times on 1.94 later turns, two cards each: .99 to 1.16
    assert 0.9 < cards_milled(test_card("Stubborn Burrowfiend"), LIMITED).yours < 1.25


def _instead(name: str, label: str) -> dict:
    """The body ``name``'s parked "instead" sentence is typed as."""
    labels = _parked(test_phase_records(name)[0])
    assert label in labels, _retire(name, "instead")
    _rec, after = _both(name, label)
    assert not _parked(after)
    (_plain, upgrade) = _bodies(after)
    return upgrade


def _spent_from(metric: dict, comparator: str, count: int) -> dict:
    qty = {"type": "ManaSpentToCast", "scope": "ResolvingActivation", "metric": metric}
    return {
        "type": "QuantityCheck",
        "lhs": {"type": "Ref", "qty": qty},
        "comparator": comparator,
        "rhs": _fixed(count),
    }


# invariant: phase's own record, whose sentence a row of ours typed until v0.148.0
@pytest.mark.parametrize(
    ("name", "asked"),
    [
        # "If the sacrificed creature was legendary, draw three cards instead."
        (
            "Nasty End",
            {
                "type": "CostPaidObjectMatchesFilter",
                "filter": _typed(
                    ["Creature"], [{"type": "HasSupertype", "value": "Legendary"}]
                ),
            },
        ),
        # "If mana from a Treasure was spent to activate this ability, ..."
        (
            "Jetmir's Fixer",
            _spent_from(
                {
                    "type": "FromSource",
                    "source_filter": _typed([{"Subtype": "Treasure"}], []),
                },
                "GT",
                0,
            ),
        ),
        # "If exactly three colors of mana were spent to activate this ability, ..."
        ("Paragon of Modernity", _spent_from({"type": "DistinctColors"}, "EQ", 3)),
        # "If you revealed a Dragon card or chose a Dragon as you cast this spell, ..."
        (
            "Dragon's Fire",
            {"type": "AdditionalCostPaid", "origin": "Printed"},
        ),
    ],
)
def test_an_instead_phase_types_itself_now(name, asked):
    """The "instead" arm hangs on the guard its sentence names."""
    (rec,) = test_phase_records(name)
    (upgrade,) = _nodes(correct_parked_sentences(rec), "ConditionInstead")
    assert asked.items() <= upgrade["inner"].items()


# invariant: phase's own record ("to that creature": the target chosen before)
@pytest.mark.parametrize("name", ["Moonlight Hunt", "Case of the Gateway Express"])
def test_a_chosen_recipient_phase_types_itself_now(name):
    (rec,) = test_phase_records(name)
    (hit,) = _nodes(correct_parked_sentences(rec), "EachSourceDealsDamage")
    slot = {"type": "ParentTargetSlot", "index": 0}
    assert hit["recipient"] == {"type": "Shared", "data": slot}


@pytest.mark.retirement_canary
def test_a_counted_target_canary():
    upgrade = _instead("Bring Low", "target_has_unknown_keyword_condition")
    counters = {
        "type": "Counters",
        "counters": {"type": "OfType", "data": "P1P1"},
        "comparator": "GE",
        "count": _fixed(1),
    }
    assert upgrade["condition"] == {
        "type": "ConditionInstead",
        "inner": {
            "type": "TargetMatchesFilter",
            "filter": _typed(["Creature"], [counters]),
            "use_lki": False,
        },
    }
    assert upgrade["effect"]["amount"] == _fixed(5)


def _removed(name: str, board=LIMITED) -> float:
    test_card_ir(name)
    return impact(test_card(name), board, "theirs")[0]


def _links(name: str) -> tuple:
    test_card_ir(name)
    return card_death_links(test_card(name))


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_an_upgrade_never_reads_under_the_spell_it_replaces(board):
    """Dragon's Fire is Lightning Strike with an option its caster takes only where it
    is better: a Dragon's power, sized under 3 on the turns it is cast, takes nothing
    away (0.455 before the floor)."""
    plain = _removed("Lightning Strike", board)
    assert plain > 0.4
    # the Dragon's power read as a bite spell's damage (shapes-2): a little above
    assert plain <= _removed("Dragon's Fire", board) < 1.05 * plain


def test_an_upgrade_reads_between_its_two_arms():
    """Bring Low: 3 damage for {3}{R}, 5 at a condition's 0.7: 0.3 x 0.615 + 0.7 x
    0.67 = 0.653 at the one condition value. A +1/+1 counter is counted (0.2 of the
    creatures; removal leftovers, reading 5): 0.8 x 0.615 + 0.2 x 0.67 = 0.626."""
    assert 0.615 < _removed("Bring Low") < 0.637


@pytest.mark.retirement_canary
@pytest.mark.parametrize("name", ["Kamahl's Will", "Nissa's Judgment"])
def test_a_chosen_recipient_canary(name):
    (rec,) = test_phase_records(name)
    (before,) = _nodes(rec, "EachSourceDealsDamage")
    triggering = {"type": "Shared", "data": {"type": "TriggeringSource"}}
    assert before["recipient"] == triggering, _retire(name, "chosen recipient")
    (after,) = _nodes(correct_parked_sentences(rec), "EachSourceDealsDamage")
    assert after["recipient"] == {"type": "Shared", "data": {"type": "ParentTarget"}}


def test_several_creatures_damage_is_one_bite():
    """Several of your creatures each deal damage equal to their power to one creature:
    a bite (Bite Down's 0.693), at 0.7 where they have to be Wolves or Werewolves; by 1
    each, as much damage as you have creatures."""
    bite = _removed("Bite Down")
    assert 0.65 < bite < 0.74
    assert _removed("Graceful Takedown") == pytest.approx(bite)
    assert _removed("Moonlight Hunt") == pytest.approx(0.7 * bite)
    assert 0.5 < _removed("Case of the Gateway Express") < 0.65
    # its choice comes after "Support 2": the chain does not open on it
    assert 0.60 < _removed("Nissa's Judgment") < 0.72
    # the creatures it counts are the sources: two of yours, one of theirs
    assert _removed("Band Together") < 0.75
    # its creature is a target chosen before the damage
    (hunt,) = [link for link in _links("Moonlight Hunt") if link.bite]
    assert hunt.targeted
    # the Wolves tapped "this way" are not read as yours, so no bite of yours
    (wolves,) = [
        link
        for link in _links("Master of the Wild Hunt")
        if link.verb == "EachSourceDealsDamage"
    ]
    assert not wolves.bite


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "affected", "changes", "condition"),
    [
        (
            "Circle of the Moon Druid",
            {"type": "SelfRef"},
            [("SetPower", 4), ("SetToughness", 2)],
            {"type": "DuringYourTurn"},
        ),
        (
            "+2 Mace",
            _typed(["Creature"], [{"type": "EquippedBy"}]),
            [("AddPower", 2), ("AddToughness", 2)],
            None,
        ),
    ],
)
def test_parked_size_canary(name, affected, changes, condition):
    (rec,) = test_phase_records(name)
    assert not rec.get("static_abilities"), _retire(name, "parked size")
    after = correct_parked_sentences(rec)
    assert not _parked(after)
    (static,) = after["static_abilities"]
    assert static["affected"] == affected
    assert [(m["type"], m["value"]) for m in static["modifications"]] == changes
    assert static["condition"] == condition


def test_the_mace_reads_as_a_plus_two_equipment():
    """+2/+2 for equip {3}, as Vulshok Morningstar's for {2}: a little under it, 5.69
    points to 5.74 (its first turn needs the mana for the card and its equip,
    G518 (d))."""
    test_card_ir("+2 Mace")
    test_card_ir("Vulshok Morningstar")
    mace, star = (
        boosted(test_card(n), LIMITED) for n in ("+2 Mace", "Vulshok Morningstar")
    )
    assert 0.98 * star.yours < mace.yours < star.yours
    assert mace.yours == pytest.approx(
        3.029, abs=0.01
    )  # the step on the same creature, 2026-12-25


# ── The third part: guarded entries, a chosen pair ─────────────────────


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "condition", "effect"),
    [
        (
            "Drowner of Truth // Drowned Jungle",
            {"type": "ManaSpentCondition", "text": "{C} was spent to cast it"},
            "Token",
        ),
        ("Sandstalker Moloch", None, "Dig"),
    ],
)
def test_a_guarded_instruction_canary(name, condition, effect):
    (rec,) = [r for r in test_phase_records(name) if r["triggers"]]
    parked = rec["triggers"][0]["execute"]["effect"]
    assert parked.get("name") == "unparsed_condition", _retire(
        name, "guarded instruction"
    )
    trig = correct_parked_sentences(rec)["triggers"][0]
    assert trig["execute"]["effect"]["type"] == effect
    if condition is not None:
        assert trig["condition"] == condition
        return
    qty = trig["condition"]["lhs"]["qty"]
    assert (qty["type"], qty["scope"]) == ("SpellsCast", "Opponents")
    assert trig["condition"]["comparator"] == "GE"
    assert trig["condition"]["rhs"] == {"type": "Fixed", "value": 1}
    colors = [f["properties"][0]["color"] for f in qty["filter"]["filters"]]
    assert colors == ["Blue", "Black"]


def test_a_guarded_entry_reads_at_the_condition_share():
    # Contagious Vorrac looks at four and keeps one too, at the same mana, unguarded:
    # each its own kind's chance, and a quarter of a card for each other that fits
    def _a_use(look):
        return cards_kept(look) + 0.25 * _others_that_fit(look, 1)

    guarded = cards_gained(test_card("Sandstalker Moloch"), LIMITED)
    plain = cards_gained(test_card("Contagious Vorrac"), LIMITED)
    found = [
        _a_use(next(iter(card_draw_links(test_card(name)))))
        for name in ("Sandstalker Moloch", "Contagious Vorrac")
    ]
    assert float(guarded) == pytest.approx(
        LIMITED.conditional * float(plain) * found[0] / found[1], rel=1e-6
    )


def test_the_spawn_of_a_guarded_cast_are_yours():
    # two tokens, about 0.6 casts of a seven-mana card a copy seen, the guard's 0.7
    card = test_card("Drowner of Truth // Drowned Jungle")
    assert 0.6 < bodies(card, LIMITED) < 1.0


# invariant: the guard alone is no reason to type an instruction the lanes read as yours
def test_a_creature_the_opponent_puts_is_no_put_of_yours():
    keys = {s.key for s in test_signals("Wumpus Aberration")}
    assert "cheat_into_play" not in keys


@pytest.mark.retirement_canary
def test_a_chosen_pair_canary():
    (rec,) = test_phase_records("Beastie Beatdown")
    assert len(rec["abilities"]) == 2, _retire("Beastie Beatdown", "chosen pair")
    (head,) = correct_parked_sentences(rec)["abilities"]
    counters = head["sub_ability"]["sub_ability"]
    assert counters["condition"]["type"] == "QuantityCheck"
    assert counters["effect"]["target"] == {"type": "ParentTargetSlot", "index": 0}
    hit = counters["sub_ability"]["effect"]
    assert hit["target"] == {"type": "ParentTargetSlot", "index": 1}
    assert hit["damage_source"] == "Target"


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_the_chosen_pair_reads_as_a_bite(board):
    assert _removed("Beastie Beatdown", board) == pytest.approx(
        _removed("Bite Down", board), rel=1e-3
    )
