"""``_card_ir.shape_compat``: a renamed phase shape written back in its old form."""

from __future__ import annotations

import json

import pytest

from mtg_utils._card_ir.shape_compat import restore_renamed_shapes
from mtg_utils._card_ir.trees import _iter_raw_dicts
from mtg_utils.testkit import test_phase_records, test_signals


def _watched(rec: dict) -> list[dict]:
    return [t["valid_card"] for t in rec.get("triggers") or () if t.get("valid_card")]


@pytest.mark.retirement_canary
def test_graveyard_owner_controller_canary():
    """Shirei, Shizo's Caretaker's "Whenever a creature with power 1 or less is put
    into your graveyard from the battlefield": phase types "your graveyard" as an
    ``Owned`` property with no controller; the stage copies the owner onto the
    controller (CR 400.3: a card goes to its owner's graveyard) and keeps the
    property."""
    (rec,) = test_phase_records("Shirei, Shizo's Caretaker")
    (before,) = _watched(rec)
    assert before.get("controller") is None, (
        "shape_compat owner-as-controller: RETIRE-READY — phase writes the "
        "graveyard trigger's controller itself again. Delete the stage and this "
        "canary."
    )
    out = restore_renamed_shapes(rec)
    (after,) = _watched(out)
    assert after["controller"] == "You"
    assert any(p.get("type") == "Owned" for p in after["properties"])
    assert before.get("controller") is None  # the input record is untouched


def test_graveyard_owner_reads_as_yours():
    idents = {(s.key, s.scope) for s in test_signals("Shirei, Shizo's Caretaker")}
    assert ("low_power_matters", "you") in idents


def test_folded_trigger_reads_each_clause_destination():
    """A folded trigger (Dreadhound) carries each zone change's destination on its
    ``zone_change_clauses``; only the graveyard clause's owner moves."""

    def owned() -> dict:
        return {
            "type": "Typed",
            "controller": None,
            "type_filters": ["Creature"],
            "properties": [{"type": "Owned", "controller": "You"}],
        }

    rec = {
        "triggers": [
            {
                "mode": "ChangesZoneAll",
                "destination": None,
                "zone_change_clauses": [
                    {"destination": "Graveyard", "valid_card": owned()},
                    {"destination": "Exile", "valid_card": owned()},
                ],
            }
        ]
    }
    out = restore_renamed_shapes(rec)
    gy, exile = out["triggers"][0]["zone_change_clauses"]
    assert gy["valid_card"]["controller"] == "You"
    assert exile["valid_card"]["controller"] is None


@pytest.mark.retirement_canary
def test_targeted_and_attached_canary():
    """Eaten by Spiders' "Destroy target creature with flying and all Equipment
    attached to that creature": phase writes a ``TargetOnly`` and one
    ``DestroyAll`` over ``Or[ParentTarget, the Equipment attached to it]``; the
    stage writes the ``Destroy`` of the target back and keeps the Equipment
    arm on the mass verb."""
    (rec,) = test_phase_records("Eaten by Spiders")
    (ability,) = rec["abilities"]
    assert ability["effect"]["type"] == "TargetOnly", (
        "shape_compat targeted-and-attached: RETIRE-READY — phase writes the "
        "targeted verb itself again. Delete the row and this canary."
    )
    out = restore_renamed_shapes(rec)
    (after,) = out["abilities"]
    assert after["effect"]["type"] == "Destroy"
    assert after["effect"]["target"] == ability["effect"]["target"]
    mass = after["sub_ability"]["effect"]
    assert mass["type"] == "DestroyAll"
    assert mass["target"]["type"] == "Typed"
    assert ability["effect"]["type"] == "TargetOnly"  # the input is untouched


@pytest.mark.parametrize(
    ("name", "ident"),
    [
        ("Eaten by Spiders", ("removal", "you")),
        ("Soul Nova", ("exile_removal", "you")),
        ("Silence the Believers", ("exile_removal", "you")),
        ("Word of Undoing", ("bounce_tempo", "you")),
        ("Portal of Sanctuary", ("permanent_recast", "you")),
    ],
)
def test_a_targeted_object_and_its_attachments_read_as_the_targeted_verb(name, ident):
    idents = {(s.key, s.scope) for s in test_signals(name)}
    assert ident in idents


def _nodes(node: object) -> list[dict]:
    return list(_iter_raw_dicts(node, lambda _d: True))


def _zero_floors(rec: dict) -> list[dict]:
    return [
        n
        for n in _nodes(rec)
        if n.get("type") == "ClampMin" and (n.get("inner") or {}).get("type") == "Ref"
    ]


@pytest.mark.retirement_canary
def test_zero_floor_canary():
    """Craterhoof Behemoth's "+X/+X, where X is the number of creatures you
    control": phase wraps the count in ``ClampMin{minimum: 0}``; the stage hands
    the reads the count itself."""
    (rec,) = test_phase_records("Craterhoof Behemoth")
    assert _zero_floors(rec), (
        "shape_compat zero floor: RETIRE-READY — phase no longer wraps a counted "
        "amount in ClampMin. Delete _is_zero_floor, its arm of _node_form and "
        "this canary."
    )
    out = restore_renamed_shapes(rec)
    assert not _zero_floors(out)
    assert any(n.get("type") == "ObjectCount" for n in _nodes(out))
    assert _zero_floors(rec)  # the input is untouched


def test_a_floored_expression_keeps_its_floor():
    # synthetic: "X minus 2", floored — the form phase wrote before v0.131.0
    floor = {
        "type": "ClampMin",
        "minimum": 0,
        "inner": {"type": "Offset", "inner": {"type": "Ref"}, "offset": -2},
    }
    rec = {"abilities": [{"effect": {"type": "Draw", "count": floor}}]}
    assert restore_renamed_shapes(rec) is rec


def test_a_floored_difference_still_loads():
    """Doran, Besieged by Time's "+X/+X, where X is the difference between its
    power and toughness" floors a ``Difference``, which the pump's slot doesn't
    take bare: the floor stays and the card keeps its tree."""
    (rec,) = test_phase_records("Doran, Besieged by Time")
    assert any(
        n.get("type") == "ClampMin" and (n.get("inner") or {}).get("type") != "Ref"
        for n in _nodes(rec)
    )
    assert "toughness_combat" in {
        s.key for s in test_signals("Doran, Besieged by Time")
    }


@pytest.mark.parametrize(
    "name", ["Craterhoof Behemoth", "Bonehoard", "Aspect of Hydra"]
)
def test_floored_counts_scale(name):
    assert "scaling_pump" in {s.key for s in test_signals(name)}


def _cant_be_targeted(rec: dict) -> list[dict]:
    return [n for n in _nodes(rec) if isinstance(n.get("mode"), dict)]


@pytest.mark.retirement_canary
@pytest.mark.parametrize("name", ["Canopy Cover", "Vines of Vastwood"])
def test_spelled_out_hexproof_canary(name):
    """ "Can't be the target of spells or abilities your opponents control" is
    what hexproof means (CR 702.11b). Phase types it as a ``CantBeTargeted``
    static mode — the static's own (Canopy Cover) or under an ``AddStaticMode``
    (Vines of Vastwood); the stage writes the keyword grant back."""
    (rec,) = test_phase_records(name)
    spelled = [
        n
        for n in _cant_be_targeted(rec)
        if n["mode"] == {"CantBeTargeted": {"who": "Opponents"}}
    ]
    assert spelled, (
        f"shape_compat spelled-out hexproof: RETIRE-READY — phase no longer types "
        f"{name}'s clause as CantBeTargeted. With both cases gone, delete the "
        "hexproof arm of _node_form and this canary."
    )
    out = restore_renamed_shapes(rec)
    assert not [
        n
        for n in _cant_be_targeted(out)
        if n["mode"] == {"CantBeTargeted": {"who": "Opponents"}}
    ]
    assert {"type": "AddKeyword", "keyword": "Hexproof"} in list(_nodes(out))
    assert ("keyword_bodies", "hexproof") in {
        (s.key, s.subject) for s in test_signals(name)
    }


@pytest.mark.retirement_canary
def test_owner_shuffles_target_canary():
    """Oblation's "The owner of target nonland permanent shuffles it into their
    library, then draws two cards": phase writes a ``TargetOnly``, a
    ``ChangeZoneAll`` of the ``ParentTarget`` and an owner-scoped shuffle and
    draw; the stage writes the targeted move and the ``ParentTargetOwner``
    player back."""
    (rec,) = test_phase_records("Oblation")
    (ability,) = rec["abilities"]
    assert ability["effect"]["type"] == "TargetOnly", (
        "shape_compat owner shuffles: RETIRE-READY — phase writes the targeted "
        "move itself again. Delete _owner_shuffle, _write_owner_shuffle and "
        "this canary."
    )
    out = restore_renamed_shapes(rec)
    (after,) = out["abilities"]
    move = after["effect"]
    assert (move["type"], move["destination"]) == ("ChangeZone", "Library")
    assert move["owner_library"] is True
    assert move["target"] == ability["effect"]["target"]
    shuffle = after["sub_ability"]
    assert shuffle["effect"] == {
        "type": "Shuffle",
        "target": {"type": "ParentTargetOwner"},
    }
    assert "player_scope" not in shuffle
    draw = shuffle["sub_ability"]
    assert draw["effect"]["target"] == {"type": "ParentTargetOwner"}
    assert draw["condition"] is None
    assert ability["effect"]["type"] == "TargetOnly"  # the input is untouched


@pytest.mark.parametrize(
    ("name", "ident"),
    [
        ("Oblation", ("removal", "you")),
        ("Oblation", ("target_player_draws", "any")),
        ("Chaos Warp", ("removal", "you")),
        ("Chaos Warp", ("cheat_into_play", "any")),
    ],
)
def test_owner_shuffles_reads_as_the_targeted_move(name, ident):
    assert ident in {(s.key, s.scope) for s in test_signals(name)}


@pytest.mark.retirement_canary
def test_single_clause_arrival_canary():
    """Disa the Restless's "Whenever a Lhurgoyf permanent card is put into your
    graveyard from anywhere other than the battlefield": phase names the watched
    card on the trigger's one zone-change clause; the stage copies it onto the
    trigger."""
    (rec,) = test_phase_records("Disa the Restless")
    before = rec["triggers"][0]
    assert before["valid_card"] is None, (
        "shape_compat single-clause arrival: RETIRE-READY — phase writes Disa the "
        "Restless's watched card on the trigger. Delete _single_clause_arrival, "
        "its use in restore_renamed_shapes and this canary."
    )
    after = restore_renamed_shapes(rec)["triggers"][0]
    assert {"Subtype": "Lhurgoyf"} in after["valid_card"]["type_filters"]
    assert after["valid_card"]["controller"] == "You"  # the owner, copied
    assert after["origin"] is None
    assert before["valid_card"] is None  # the input is untouched
    assert {"subtype_ref|you|Lhurgoyf"} <= {
        f"{s.key}|{s.scope}|{s.subject}" for s in test_signals("Disa the Restless")
    }


@pytest.mark.retirement_canary
def test_self_owned_by_you_canary():
    """Zodiac Dragon's "When this creature is put into your graveyard from the
    battlefield": phase types the watched card as ``And[SelfRef, a card you
    own]``; the stage writes the bare ``SelfRef`` back."""
    (rec,) = test_phase_records("Zodiac Dragon")
    (before,) = _watched(rec)
    assert before["type"] == "And", (
        "shape_compat self owned by you: RETIRE-READY — phase writes Zodiac "
        "Dragon's watched card as SelfRef again. Delete _is_self_owned_by_you, "
        "its arm of _node_form and this canary."
    )
    (after,) = _watched(restore_renamed_shapes(rec))
    assert after == {"type": "SelfRef"}
    assert before["type"] == "And"  # the input is untouched
    assert "self_recurring" in {s.key for s in test_signals("Zodiac Dragon")}


# ── phase v0.148.0 ───────────────────────────────────────────────────────────


def _holding(rec: dict, wanted: object) -> int:
    """How many places of ``rec`` hold exactly ``wanted``: a dict, a list's item,
    a field's value."""
    found = 0
    for node in _nodes(rec):
        for value in node.values():
            items = value if isinstance(value, list) else [value]
            found += sum(1 for item in items if item == wanted)
    return found


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "new", "old"),
    [
        pytest.param(
            "Agent of Treachery",
            {"type": "Not", "prop": {"type": "Owned", "controller": "You"}},
            {"type": "Owned", "controller": "Opponent"},
            id="not_owned_by_you",
        ),
        pytest.param(
            "Anti-Venom, Horrifying Healer",
            {"type": "PreventionDamageAmount", "basis": "Offered"},
            {"type": "EventContextAmount"},
            id="event_amount",
        ),
        pytest.param(
            "Hurska Sweet-Tooth",
            {"type": "LifeGained", "basis": "TriggeringEvent"},
            {"type": "EventContextAmount"},
            id="event_amount_life",
        ),
        pytest.param(
            "Secluded Starforge",
            {"requirement": "announced_x"},
            {"requirement": "count", "count": 4294967295},
            id="tapped_x",
        ),
        pytest.param(
            "Chandra, Chill of Compliance",
            {"SpellProperty": "Noncreature"},
            {"SpellType": "Noncreature"},
            id="spell_property",
        ),
        pytest.param(
            "Elfhame Druid",
            {"SpellProperty": "Kicked"},
            {"SpellType": "Kicked"},
            id="spell_property_kicked",
        ),
        pytest.param(
            "Pillar of the Paruns",
            {"SpellWithColorCount": {"comparator": "GE", "count": 2}},
            {"SpellType": "Multicolored"},
            id="spell_property_multicolored",
        ),
        pytest.param(
            "Vizier of the Menagerie",
            {"MayLookAtTopOfLibrary": {"library": "You"}},
            "MayLookAtTopOfLibrary",
            id="bare_names",
        ),
        pytest.param(
            "Wildgrowth Walker",
            {"Explored": {"revealed": None}},
            "Explored",
            id="bare_names_explored",
        ),
        pytest.param(
            "Firkraag, Cunning Instigator",
            {"DefendingPlayer": {"reading": "AsDeclared"}},
            "DefendingPlayer",
            id="bare_names_defending_player",
        ),
        pytest.param(
            # "That creature deals damage equal to its power to target creature …"
            "Vivien's Invocation",
            {"Referent": {"object": None}},
            "Target",
            id="the_dealer_an_earlier_step_named",
        ),
        pytest.param(
            "Command Bridge",  # "sacrifice it unless you tap an untapped ..."
            {"type": "OriginalController"},
            {"type": "Controller"},
            id="you_pay",
        ),
        pytest.param(
            "Phyrexian Unlife",
            {"RuleModExemption": {"action": "ZeroLife"}},
            "CantLoseTheGame",
            id="zero_life",
        ),
        pytest.param(
            "Comet Storm",
            {
                "type": "Or",
                "filters": [
                    {"type": "Player"},
                    {
                        "type": "Typed",
                        "type_filters": [
                            {"AnyOf": ["Creature", "Planeswalker", "Battle"]}
                        ],
                        "controller": None,
                        "properties": [],
                    },
                ],
            },
            {"type": "Any"},
            id="any_target_spelled_out",
        ),
        pytest.param(
            "Expel the Interlopers",
            {"type": "PlayerChosenNumber", "player": {"type": "Controller"}},
            {"type": "ChosenNumber"},
            id="chosen_number",
        ),
    ],
)
def test_renamed_node_canary(name, new, old):
    """A node v0.148.0 or v0.155.0 renamed and nothing more: the old form, wherever
    the record holds the new one, and the input untouched."""
    (rec,) = test_phase_records(name)
    places = _holding(rec, new)
    assert places, (
        f"shape_compat {new}: RETIRE-READY — phase no longer writes it on {name}. "
        "Delete the row and this case."
    )
    was = _holding(rec, old)
    out = restore_renamed_shapes(rec)
    assert _holding(out, new) == 0
    assert _holding(out, old) == was + places
    assert _holding(rec, new) == places


def test_a_mode_that_says_more_keeps_its_field():
    """Nicanzil, Current Conductor watches a land and a nonland apart, and the other
    names of the ``SpellProperty`` say what phase parked before: neither has an
    old form."""
    (nicanzil,) = test_phase_records("Nicanzil, Current Conductor")
    out = restore_renamed_shapes(nicanzil)
    revealed = [t["mode"]["Explored"]["revealed"] for t in out["triggers"]]
    assert revealed == ["Land", "Nonland"]
    (jasmine,) = test_phase_records("Jasmine Boreal of the Seven")
    assert _holding(restore_renamed_shapes(jasmine), {"SpellProperty": "NoAbilities"})


def _token_steps(ability: dict | None) -> list[str]:
    out = []
    while ability:
        made = ability["effect"]
        out.append(made["name"] if made["type"] == "Token" else made["type"])
        ability = ability.get("sub_ability")
    return out


@pytest.mark.retirement_canary
def test_one_instructions_tokens_canary():
    """ "Create a 1/1 green Snake creature token, a 2/2 green Wolf creature token, and
    a 3/3 green Elephant creature token" (Bestial Menace): one ``Token`` with two
    ``additional_members``, written back as three steps in the printed order."""
    (rec,) = test_phase_records("Bestial Menace")
    (spell,) = rec["abilities"]
    assert len(spell["effect"].get("additional_members") or ()) == 2, (
        "shape_compat token members: RETIRE-READY — phase writes one instruction's "
        "tokens as steps again. Delete _token_chain and this canary."
    )
    (out,) = restore_renamed_shapes(rec)["abilities"]
    assert _token_steps(out) == ["Snake", "Wolf", "Elephant"]
    assert "additional_members" not in out["effect"]


def test_what_follows_the_tokens_follows_the_last():
    """A Killer Among Us: a Human, a Merfolk and a Goblin, then "secretly choose"."""
    (rec,) = test_phase_records("A Killer Among Us")
    (trigger,) = restore_renamed_shapes(rec)["triggers"]
    assert _token_steps(trigger["execute"]) == ["Human", "Merfolk", "Goblin", "Choose"]


@pytest.mark.retirement_canary
def test_named_death_canary():
    """ "When that creature dies this turn, Searing Blood deals 3 damage to the
    creature's controller": a delayed trigger that watches the first target go
    from the battlefield to a graveyard (CR 700.4), written back ``WhenDies``."""
    (rec,) = test_phase_records("Searing Blood")
    delayed = rec["abilities"][0]["sub_ability"]["effect"]
    assert delayed["condition"]["type"] == "WheneverEvent", (
        "shape_compat named death: RETIRE-READY — phase writes WhenDies itself. "
        "Delete _is_named_death and this canary."
    )
    out = restore_renamed_shapes(rec)["abilities"][0]["sub_ability"]["effect"]
    assert out["condition"] == {
        "type": "WhenDies",
        "filter": {"type": "ParentTarget"},
        "lifetime": "ThisTurn",
    }


def test_any_creatures_death_is_no_named_death():
    """Death Frenzy's "Whenever a creature dies this turn" watches every creature."""
    (rec,) = test_phase_records("Death Frenzy")
    kinds = [
        n["condition"]["type"]
        for n in _iter_raw_dicts(
            restore_renamed_shapes(rec),
            lambda d: d.get("type") == "CreateDelayedTrigger",
        )
    ]
    assert kinds == ["WheneverEvent"]


def _limits(rec: dict) -> list[tuple]:
    return [(t["mode"], t["constraint"], t["condition"]) for t in rec["triggers"]]


@pytest.mark.retirement_canary
def test_its_controller_sacrifices_it_canary():
    """Killing Wave: "its controller sacrifices it unless they pay X life"."""
    (rec,) = test_phase_records("Killing Wave")
    target = rec["abilities"][0]["effect"]["target"]
    assert target["type"] == "And", (
        "shape_compat of a permanent its controller sacrifices: RETIRE-READY — phase "
        "writes the ParentTarget alone. Delete the fixed form and this canary."
    )
    out = restore_renamed_shapes(rec)
    assert out["abilities"][0]["effect"]["target"] == {"type": "ParentTarget"}


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "constraint", "player"),
    [
        # "Whenever you gain life during your turn": the limit alone
        ("Vampire Scrivener", "OnlyDuringYourTurn", None),
        # "... becomes tapped during your turn, ... triggers only once each turn"
        ("Interface Ace", "OncePerTurn", "Controller"),
        # "Whenever an opponent casts a spell during their turn"
        ("Sandswirl Wanderglyph", None, "TriggeringPlayer"),
    ],
)
def test_turn_of_the_event_canary(name, constraint, player):
    rec, *_front = test_phase_records(name)
    assert '"EventTime"' in json.dumps(rec["triggers"]), (
        f"shape_compat turn of the event: RETIRE-READY — phase has {name}'s turn as a "
        "constraint or a plain condition again. Delete the row and this canary."
    )
    turn = player and {"type": "DuringPlayersTurn", "player": {"type": player}}
    limit = constraint and {"type": constraint}
    out = _limits(restore_renamed_shapes(rec))
    assert (limit, turn) in [(held, asked) for _mode, held, asked in out]


def test_the_turn_of_a_step_is_the_step_itself():
    """ "At the beginning of your second main phase" (Acrobatic Cheerleader)."""
    (rec,) = test_phase_records("Acrobatic Cheerleader")
    ((mode, _limit, asked),) = _limits(restore_renamed_shapes(rec))
    assert mode == "Phase"
    assert "DuringPlayersTurn" not in json.dumps(asked)


@pytest.mark.retirement_canary
def test_first_time_each_turn_canary():
    """ "Whenever one or more creature cards leave your graveyard for the first time
    each turn" and the like: an ability that triggers once a turn (Crawling
    Sensation)."""
    (rec,) = test_phase_records("Crawling Sensation")
    firsts = [t for t in rec["triggers"] if t.get("zone_change_occurrence")]
    assert firsts, (
        "shape_compat first time each turn: RETIRE-READY — phase has it as a "
        "constraint again. Delete the row and this canary."
    )
    out = restore_renamed_shapes(rec)
    assert {"type": "OncePerTurn"} in [t["constraint"] for t in out["triggers"]]
    assert not any(t.get("zone_change_occurrence") for t in out["triggers"])


@pytest.mark.retirement_canary
@pytest.mark.parametrize("name", ["Sengir Vampire", "Unscythe, Killer of Kings"])
def test_dealt_damage_of_the_event_canary(name):
    (rec,) = test_phase_records(name)
    (was,) = [t["condition"] for t in rec["triggers"]]
    assert was["type"] == "EventTime", (
        f"shape_compat damage of the event: RETIRE-READY — phase has {name}'s as the "
        "condition itself again. Delete the row and this canary."
    )
    (now,) = [t["condition"] for t in restore_renamed_shapes(rec)["triggers"]]
    assert now == was["condition"]


def _casts(rec: dict) -> list[dict]:
    held = [n for n in _nodes(rec) if isinstance(n.get("effect"), dict)]
    return [n for n in held if n["effect"]["type"] == "CastFromZone"]


@pytest.mark.retirement_canary
def test_paid_offer_canary():
    """ "You may cast that card": Chandra, Torch of Defiance."""
    (rec,) = test_phase_records("Chandra, Torch of Defiance")
    (cast,) = _casts(rec)
    assert not cast["optional"], (
        "shape_compat paid offer: RETIRE-READY — phase says it is an offer again. "
        "Delete the row and this canary."
    )
    (now,) = _casts(restore_renamed_shapes(rec))
    assert now == {**cast, "optional": True}
