"""``_card_ir.misparsed_shapes``: a shape phase misparses, rewritten on the raw record
before strict load."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.draw_impact import cards_gained, inputs
from mtg_utils._analysis.links.draw_impact import counted_links as draw_links
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, cast_by
from mtg_utils._analysis.roles import is_board_wipe, role_of
from mtg_utils._card_ir.clause_grammar import (
    rest_destroyed,
    sacrificed_guard,
    targets_you_own,
)
from mtg_utils._card_ir.misparsed_shapes import correct_misparsed_shapes
from mtg_utils.testkit import test_card, test_phase_records, test_signals


def _effects(rec: dict) -> list[dict]:
    """Each head ability's effect: the face's abilities and its triggers' bodies."""
    bodies = [*(rec.get("abilities") or ()), *(t["execute"] for t in rec["triggers"])]
    return [b["effect"] for b in bodies]


def _keys(name: str) -> set[str]:
    return {s.key for s in test_signals(name)}


@pytest.mark.retirement_canary
def test_self_damage_sweep_canary():
    """Solar Blaze's "Each creature deals damage to itself equal to its power":
    phase types the targeted form's ``DealDamage`` with the target dropped, so it
    heads the ability with a ``ParentTarget`` that names nothing. The stage
    rewrites it to a ``DamageAll`` over every creature."""
    (rec,) = test_phase_records("Solar Blaze")
    (before,) = _effects(rec)
    assert before["type"] == "DealDamage", (
        "misparsed_shapes self-damage sweep: RETIRE-READY — phase types Solar "
        "Blaze's population itself. Delete the sweep row of misparsed_shapes (the "
        "module, once it holds no row) and this canary."
    )
    assert before["target"] == {"type": "ParentTarget"}
    (after,) = _effects(correct_misparsed_shapes(rec))
    assert after["type"] == "DamageAll"
    assert after["target"]["type_filters"] == ["Creature"]
    assert after["amount"] == before["amount"]
    assert after["damage_source"] == "Target"
    assert _effects(rec)[0]["type"] == "DealDamage"  # the input is untouched


@pytest.mark.parametrize("name", ["Solar Blaze", "Wave of Reckoning", "The Akroan War"])
def test_self_damage_sweep_is_a_board_wipe(name):
    """Each creature is dealt damage equal to its power (CR 120.3e) and one whose
    toughness is no greater dies (704.5g). No creature of yours sizes the
    damage, so it is no power-as-damage payoff (``crosswalk.power_is_yours``)."""
    assert "mass_removal" in _keys(name)
    assert "damage_equal_power" not in _keys(name)
    assert is_board_wipe(test_card(name))
    assert "board_wipe" in role_of(test_card(name))


@pytest.mark.parametrize(
    "name",
    [
        "Repentance",  # "Target creature deals damage to itself …": after a target
        "Stuffy Doll",  # "This creature deals 1 damage to itself": a fixed amount
    ],
)
def test_one_creature_damaging_itself_is_no_sweep(name):
    (rec,) = test_phase_records(name)
    assert correct_misparsed_shapes(rec) is rec
    assert "mass_removal" not in _keys(name)


@pytest.mark.retirement_canary
def test_split_coin_flip_canary():
    """Desperate Gambit's "flip a coin. If you win the flip, … If you lose the
    flip, …": phase types two flips, the first with only its ``win_effect`` and
    its ``sub_ability`` a second with only its ``lose_effect``. The stage moves
    the losing outcome onto the first flip."""
    (rec,) = test_phase_records("Desperate Gambit")
    head = rec["abilities"][0]["sub_ability"]
    flip, second = head["effect"], head["sub_ability"]["effect"]
    assert second["type"] == "FlipCoins", (
        "misparsed_shapes split coin flip: RETIRE-READY — phase types Desperate "
        "Gambit's one flip. Delete the split-flip row of misparsed_shapes and "
        "this canary."
    )
    assert flip["lose_effect"] is None
    assert second["win_effect"] is None
    after = correct_misparsed_shapes(rec)["abilities"][0]["sub_ability"]
    assert after["effect"]["win_effect"] == flip["win_effect"]
    assert after["effect"]["lose_effect"] == second["lose_effect"]
    assert after["sub_ability"] is None
    assert rec["abilities"][0]["sub_ability"]["effect"]["lose_effect"] is None


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "path"),
    [
        # "Flip a coin at the beginning of the next end step. If you lose the
        # flip, sacrifice that creature." — inside the activation's delayed
        # trigger
        ("Goblin Kites", ("abilities", 0, "sub_ability", "effect", "effect")),
        # "flip a coin at end of combat. If you lose the flip, an opponent gains
        # control of ~" — inside the attack trigger's delayed trigger
        ("Fickle Efreet", ("triggers", 0, "execute", "effect", "effect")),
    ],
)
def test_split_delayed_coin_flip_canary(name, path):
    """The delayed form of the split flip: an outcome-less ``FlipCoins`` whose
    ``sub_ability`` is a lose-only one. The stage moves the losing outcome onto
    the first flip."""
    (rec,) = test_phase_records(name)

    def body(r: dict) -> dict:
        node: object = r
        for step in path:
            node = node[step]  # type: ignore[index]
        assert isinstance(node, dict)
        return node

    before = body(rec)
    second = (before.get("sub_ability") or {}).get("effect") or {}
    assert second.get("type") == "FlipCoins", (
        f"misparsed_shapes split coin flip: RETIRE-READY — phase types {name}'s "
        "one delayed flip. Drop the outcome-less form from the split-flip row "
        "and this canary."
    )
    assert before["effect"]["win_effect"] is None
    assert before["effect"]["lose_effect"] is None
    after = body(correct_misparsed_shapes(rec))
    assert after["effect"]["lose_effect"] == second["lose_effect"]
    assert after["sub_ability"] is None


def test_split_delayed_flips_losing_outcome_is_a_drawback():
    """Losing control of the card (Fickle Efreet) is no blocked-creature payoff,
    and no attack payoff either: the trigger's only outcome is a drawback."""
    assert not {"blocked_matters", "attack_matters"} & _keys("Fickle Efreet")
    # a real "attacks or blocks" reward keeps its attack payoff
    assert "attack_matters" in _keys("Elder Gargaroth")


def test_desperate_gambits_losing_prevention_is_no_shield():
    """The losing outcome prevents the damage of the source the winning one
    doubles: a drawback of the gamble, not a prevention shield."""
    keys = _keys("Desperate Gambit")
    assert "damage_doubling" in keys
    assert not {"damage_prevention", "board_protection"} & keys


@pytest.mark.retirement_canary
def test_chosen_card_type_sweep_canary():
    """Season of Gathering's "Choose artifact or enchantment. Destroy all
    permanents of the chosen type": phase reads the choice as a creature type
    over every permanent. The stage writes the sweep over the listed card
    types, and the wipe read then sees no creatures in it."""
    (rec,) = test_phase_records("Season of Gathering")
    body = next(
        b for b in rec["abilities"] if (b.get("effect") or {}).get("type") == "Choose"
    )
    swept = body["sub_ability"]["effect"]["target"]
    assert [p["type"] for p in swept.get("properties") or ()] == [
        "IsChosenCreatureType"
    ], (
        "misparsed_shapes chosen card type: RETIRE-READY — phase types Season "
        "of Gathering's chosen card type. Delete the chosen-card-type row of "
        "misparsed_shapes and this canary."
    )
    after = correct_misparsed_shapes(rec)
    fixed = next(
        b for b in after["abilities"] if (b.get("effect") or {}).get("type") == "Choose"
    )["sub_ability"]["effect"]["target"]
    assert fixed["type"] == "Or"
    assert [f["type_filters"] for f in fixed["filters"]] == [
        ["Artifact"],
        ["Enchantment"],
    ]
    from mtg_utils._analysis.job_quality import board_wipe

    assert board_wipe.features(test_card("Season of Gathering"))["creatures"] == 0.0


@pytest.mark.retirement_canary
def test_its_controller_manifests_canary():
    """Unwanted Remake's "Its controller manifests dread": phase drops the
    player. The stage writes Fateful Absence's ``ParentObjectTargetController``."""
    (rec,) = test_phase_records("Unwanted Remake")
    sub = rec["abilities"][0]["sub_ability"]
    assert not sub.get("player_scope"), (
        "misparsed_shapes its-controller manifest: RETIRE-READY — phase types "
        "Unwanted Remake's player. Delete the row and this canary."
    )
    fixed = correct_misparsed_shapes(rec)["abilities"][0]["sub_ability"]
    assert fixed["player_scope"] == {"type": "ParentObjectTargetController"}


@pytest.mark.retirement_canary
def test_equipped_attack_canary():
    """Akiri, Fearless Voyager's "attack a player with one or more equipped
    creatures": phase leaves the trigger's mode ``Unknown``. The stage writes
    the attack and its attackers back."""
    (rec,) = test_phase_records("Akiri, Fearless Voyager")
    parked = [t for t in rec["triggers"] if isinstance(t["mode"], dict)]
    assert parked, (
        "misparsed_shapes equipped attack: RETIRE-READY — phase types Akiri's "
        "attack trigger. Delete the row and this canary if it names the "
        "attackers on valid_card; else narrow the row back to a YouAttack mode."
    )
    fixed = next(
        t for t in correct_misparsed_shapes(rec)["triggers"] if t["mode"] == "YouAttack"
    )
    assert fixed["valid_card"]["properties"] == [
        {"type": "HasAttachment", "kind": "Equipment"}
    ]
    assert ("voltron_matters", "you") in {
        (s.key, s.scope) for s in test_signals("Akiri, Fearless Voyager")
    }


@pytest.mark.parametrize(
    ("line", "kind"),
    [
        (
            "Whenever you attack a player with one or more equipped creatures",
            "Equipment",
        ),
        # synthetic: the Aura form, and two lines that are other events
        ("Whenever you attack with one or more enchanted creatures", "Aura"),
        ("Whenever you attack with one or more Zombies", None),
        ("Whenever you attack with one or more equipped creatures and a Knight", None),
    ],
)
def test_attached_attackers_grammar(line, kind):
    from mtg_utils._card_ir.clause_grammar import attached_attackers_kind

    assert attached_attackers_kind(line) == kind


@pytest.mark.retirement_canary
def test_umbra_armor_grant_canary():
    """Umbra Mystic's "Auras attached to permanents you control have umbra
    armor": phase leaves it unparsed. The stage writes the TotemArmor grant."""
    (rec,) = test_phase_records("Umbra Mystic")
    assert any(
        (b.get("effect") or {}).get("type") == "Unimplemented"
        for b in rec.get("abilities") or ()
    ), (
        "misparsed_shapes umbra armor grant: RETIRE-READY — phase types Umbra "
        "Mystic's static. Once no parked line reads as a grant, delete the "
        "parked-grant row, clause_grammar.subtype_keyword_grant (and _SUBTYPE) "
        "and this canary; keep the umbra armor keyword in GRANT_KEYWORDS."
    )
    fixed = correct_misparsed_shapes(rec)
    grant = fixed["static_abilities"][-1]
    assert grant["modifications"] == [{"type": "AddKeyword", "keyword": "TotemArmor"}]
    assert grant["affected"] == {
        "type": "Typed",
        "type_filters": [{"Subtype": "Aura"}],
        "controller": "You",
        "properties": [],
    }
    assert grant["description"] == rec["abilities"][0]["effect"]["description"]
    assert not fixed["abilities"]


@pytest.mark.parametrize(
    "line",
    [
        # synthetic lines: a grantee that isn't yours alone, and grants beside
        # a pump, which the rewrite would drop
        "Wizards your team controls have flying.",
        "Enchanted creatures each get +1/+1 and have hexproof.",
        "Equipment you control have hexproof and get +1/+1.",
    ],
)
def test_only_a_bare_grant_to_your_subtype_is_rebuilt(line):
    from mtg_utils._card_ir.clause_grammar import subtype_keyword_grant

    assert subtype_keyword_grant(line) is None


def test_a_parked_grant_reads_its_subtype_and_keywords():
    from mtg_utils._card_ir.clause_grammar import subtype_keyword_grant

    line = (
        "Static pattern matched but line failed static parser: "
        "Auras attached to permanents you control have umbra armor."
    )
    assert subtype_keyword_grant(line) == ("Aura", frozenset({"totem armor"}))
    assert subtype_keyword_grant("Equipment you control have hexproof.") == (
        "Equipment",
        frozenset({"hexproof"}),
    )


@pytest.mark.retirement_canary
def test_relative_power_return_canary():
    """Mirko, Obsessive Theorist returns "target creature card with power less
    than ~'s": phase v0.118.0 keeps only InZone Graveyard and Owned You on the
    target. The stage adds the ``PtComparison`` power ``LT`` the source's
    power (Apprentice Sharpshooter's form), so the commander's need reads the
    bound off the tree (2026-11-02)."""
    (rec,) = test_phase_records("Mirko, Obsessive Theorist")

    def target(r):
        (trig,) = [
            t
            for t in r.get("triggers") or ()
            if "power less than" in str(t.get("description") or "")
        ]
        return trig["execute"]["effect"]["target"]

    before = target(rec)["properties"]
    assert not any(p["type"] == "PtComparison" for p in before), (
        "misparsed_shapes relative power return: RETIRE-READY — phase types "
        "Mirko's power bound. Delete the power-return row and this canary."
    )
    after = target(correct_misparsed_shapes(rec))["properties"]
    (bound,) = [p for p in after if p["type"] == "PtComparison"]
    assert bound["comparator"] == "LT"
    assert bound["stat"] == "Power"


@pytest.mark.retirement_canary
def test_countered_exile_instead_canary():
    """Dissipate's "If that spell is countered this way, exile it instead of
    putting it into its owner's graveyard": phase types the exile as a move
    ``origin: Graveyard``. "Instead" makes it a replacement (CR 614.1a), so the
    spell goes from the stack to exile and the stage clears the ``origin``."""
    (rec,) = test_phase_records("Dissipate")
    (body,) = rec["abilities"]
    assert body["effect"]["type"] == "Counter"
    before = (body.get("sub_ability") or {}).get("effect") or {}
    assert before.get("origin") == "Graveyard", (
        "misparsed_shapes countered exile: RETIRE-READY — phase no longer types "
        "Dissipate's exile as a move out of the graveyard. Delete the countered-"
        "exile row of misparsed_shapes and this canary, and check that "
        "crosswalk.diverts_from_graveyard still reads phase's new form."
    )
    assert before["destination"] == "Exile"
    after = correct_misparsed_shapes(rec)["abilities"][0]["sub_ability"]["effect"]
    assert after["origin"] is None
    assert after["destination"] == "Exile"
    assert after["target"] == {"type": "ParentTarget"}
    assert before["origin"] == "Graveyard"  # the input is untouched


@pytest.mark.parametrize("name", ["Dissipate", "Force of Negation", "No More Lies"])
def test_countered_exile_is_no_graveyard_card(name):
    """The graveyard the countered spell is kept out of is no graveyard the card
    plays with: no ``graveyard_matters``, still a counterspell."""
    keys = _keys(name)
    assert "graveyard_matters" not in keys
    assert "counter_control" in keys


def test_countered_exile_keeps_a_real_graveyard_clause():
    """Devious Cover-Up exiles the countered spell instead AND returns cards from
    your graveyard to your library: the second clause still reads."""
    assert ("graveyard_matters", "you") in {
        (s.key, s.scope) for s in test_signals("Devious Cover-Up")
    }


@pytest.mark.retirement_canary
@pytest.mark.parametrize("name", ["Goliath Daydreamer", "Gandalf of the Secret Fire"])
def test_cast_trigger_exile_instead_canary(name):
    """Goliath Daydreamer's "exile that card with a dream counter on it instead of
    putting it into your graveyard as it resolves" (Gandalf's, with three time
    counters): phase types the exile of the cast spell as a move ``origin:
    Graveyard``. The stage clears the ``origin`` and keeps the counters."""
    (rec,) = test_phase_records(name)
    cast = next(t for t in rec["triggers"] if t["mode"] == "SpellCast")
    before = cast["execute"]["effect"]
    assert before.get("origin") == "Graveyard", (
        f"misparsed_shapes cast-trigger exile: RETIRE-READY — phase no longer types "
        f"{name}'s exile as a move out of the graveyard. Delete the "
        "SpellCast arm of the spell-exiled-instead row and this canary, and check "
        "that crosswalk.diverts_from_graveyard still reads phase's new form."
    )
    after = next(
        t for t in correct_misparsed_shapes(rec)["triggers"] if t["mode"] == "SpellCast"
    )["execute"]["effect"]
    assert after["origin"] is None
    assert after["destination"] == "Exile"
    assert after["enter_with_counters"] == before["enter_with_counters"]


@pytest.mark.parametrize(
    "name",
    [
        # a cast trigger exiling its spell (corrected)
        "Goliath Daydreamer",
        "Gandalf of the Secret Fire",
        # phase's own ExileResolvingSpellInsteadOfGraveyard
        "Feather, the Redeemed",
        "Lilah, Undefeated Slickshot",
        "River Song's Diary",
        "Rod of Absorption",
        # the mana rider phase parks (the recovery grammar's exile_instead)
        "Forger's Foundry",
        # a replacement of its own discard
        "Dodecapod",
        "Loxodon Smiter",
        "Nullhide Ferox",
        "Obstinate Baloth",
        "Wilt-Leaf Liege",
        # modal: claimed by its mode's description
        "Defabricate",
    ],
)
def test_a_graveyard_the_card_never_reaches_is_no_graveyard_card(name):
    """ "Instead of putting it into … graveyard" names a destination a replacement
    takes the card away from (CR 614.1a): no ``graveyard_matters``."""
    assert "graveyard_matters" not in _keys(name)


@pytest.mark.parametrize(
    ("name", "scope"),
    [
        ("Rest in Peace", "any"),  # any card's move to a graveyard: graveyard hate
        ("Leyline of the Void", "opponents"),
        ("Spellweaver Volute", "you"),  # its cast trigger exiles another object
    ],
)
def test_a_graveyard_replacement_that_is_hate_keeps_its_signal(name, scope):
    assert ("graveyard_matters", scope) in {
        (s.key, s.scope) for s in test_signals(name)
    }


@pytest.mark.parametrize(
    ("name", "diverts"),
    [
        ("Loxodon Smiter", True),  # its own discard, onto the battlefield instead
        ("Goliath Daydreamer", True),  # its cast trigger exiles the spell instead
        ("Rest in Peace", False),  # any card's move to a graveyard: hate
        ("Spellweaver Volute", False),  # its cast trigger exiles another object
    ],
)
def test_diverts_from_graveyard_reads_the_ability(name, diverts):
    from mtg_utils._card_ir.crosswalk import diverts_from_graveyard
    from mtg_utils._card_ir.trees import trees_for
    from mtg_utils.testkit import test_card_ir

    test_card_ir(name)  # seeds the card's trees from the snapshot
    units = [u for t in trees_for(test_card(name)) for u in t.units]
    assert any(diverts_from_graveyard(u) for u in units) is diverts


# ── A pump phase parks ──────────────────────────────────────────────────────────


def _at(rec: dict, path: tuple) -> dict:
    node: object = rec
    for step in path:
        node = node[step]  # type: ignore[index]
    assert isinstance(node, dict)
    return node


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "path", "tag", "target"),
    [
        # (card, where the residue sits, the typed pump's tag, its target)
        ("Freelance Muscle", ("triggers", 0, "execute"), "Pump", {"type": "SelfRef"}),
        (
            "Bronze Cudgels",
            ("abilities", 0),
            "PumpAll",
            {
                "type": "Typed",
                "type_filters": ["Creature"],
                "controller": None,
                "properties": [{"type": "EquippedBy"}],
            },
        ),
        (
            "General Tazri",
            ("abilities", 0),
            "PumpAll",
            {
                "type": "Typed",
                "type_filters": ["Creature", {"Subtype": "Ally"}],
                "controller": "You",
                "properties": [],
            },
        ),
        (
            "Huntmaster Liger",
            ("triggers", 0, "execute"),
            "PumpAll",
            {
                "type": "Typed",
                "type_filters": ["Creature"],
                "controller": "You",
                "properties": [{"type": "Another"}],
            },
        ),
        ("Keldon Battlewagon", ("abilities", 0), "Pump", {"type": "SelfRef"}),
        (
            "Pack Attack",
            ("abilities", 0),
            "PumpAll",
            {
                "type": "Typed",
                "type_filters": ["Creature"],
                "controller": None,
                "properties": [{"type": "Attacking"}],
            },
        ),
        (
            "Razorfield Ripper",
            ("triggers", 0, "execute", "sub_ability"),
            "Pump",
            {"type": "TriggeringSource"},
        ),
        (
            "Velukan Dragon",
            ("triggers", 0, "execute", "sub_ability"),
            "Pump",
            {"type": "SelfRef"},
        ),
        # "Tap an untapped red creature you control other than ~: ~ gets +X/+0"
        ("Impelled Giant", ("abilities", 0), "Pump", {"type": "SelfRef"}),
        # the back face: "… Return that card to your hand. ~ gets +X/+0 until
        # end of turn, where X is the mana value of that card."
        (
            "The Kami War // O-Kagachi Made Manifest",
            ("triggers", 0, "execute", "sub_ability", "sub_ability"),
            "Pump",
            {"type": "SelfRef"},
        ),
        # a clause parked whole that is the pump itself, after "Untap all
        # creatures you control"
        (
            "Gideon, Martial Paragon",
            ("abilities", 0, "sub_ability"),
            "PumpAll",
            {"type": "TrackedSet", "id": 0},
        ),
    ],
    ids=lambda case: case if isinstance(case, str) else "",
)
def test_parked_pump_canary(name, path, tag, target):
    """A pump phase parks: by an X it can't bind, only the binding is left
    ("it gets +X/+X until end of turn, where X is …"); after a mass effect, the
    whole clause ("Those creatures get +1/+1 until end of turn"). The stage
    writes the pump back as the node phase types for those words elsewhere, and
    the face still loads."""
    face = name.split(" // ")[-1]  # the pump's face: the last one named
    (rec,) = (r for r in test_phase_records(name) if r["name"] == face)
    parked = _at(rec, path)["effect"]
    assert parked.get("type") == "Unimplemented", (
        f"misparsed_shapes parked pump: RETIRE-READY — phase types {name}'s "
        "pump. Once no residue reads as a pump, delete the row, "
        "clause_grammar.parked_pump and this canary."
    )
    body = _at(correct_misparsed_shapes(rec), path)
    assert body["effect"]["type"] == tag
    assert body["effect"]["target"] == target
    x_sized = parked.get("name") == "where_x_binding"
    assert body["effect"]["power"] == (
        {"type": "Variable", "value": "X"} if x_sized else {"type": "Fixed", "value": 1}
    )
    assert body["duration"] == "UntilEndOfTurn"
    assert test_signals(name), f"{name} builds no tree after the rewrite"


def test_a_where_x_pump_reads_as_the_pump_it_is():
    """The rewritten pumps reach the lanes a typed pump reaches, with no lane
    taught the residue: a team pump, a self pump, a combat buff."""

    def idents(name):
        return {(s.key, s.scope, s.subject) for s in test_signals(name)}

    assert ("effect_boost", "you", "") in idents("General Tazri")
    assert ("effect_boost", "you", "") in idents("Huntmaster Liger")
    assert ("team_boost_or_grant", "you", "pump") in idents("Huntmaster Liger")
    assert ("self_boost", "you", "activated") in idents("Keldon Battlewagon")
    assert ("voltron_makers", "you", "pump") in idents("Bronze Cudgels")
    assert ("combat_trigger_boost", "you", "") in idents("Razorfield Ripper")


def test_only_a_pumps_own_residue_is_rewritten():
    """The row reads two residues: the binding of a pump's X and the "those
    creatures get" rider after a mass untap. A whole trigger parked under
    another name is left alone, however much its last words read as a pump."""
    whole = "Whenever ~ attacks, creatures you control get +1/+0 until end of turn."
    rec = {
        "name": "Zzyx Test Bannerman",
        "abilities": [
            {
                "effect": {
                    "type": "Unimplemented",
                    "name": "static_structure",
                    "description": whole,
                },
                "description": whole,
            }
        ],
    }
    assert correct_misparsed_shapes(rec) is rec


def test_it_after_a_targeted_effect_is_not_guessed():
    """ "It" after an effect that names an object may be that object, which phase
    writes ``ParentTarget``; after "you get {E}" it is the trigger's own source
    (Razorfield Ripper, in the canary). The first is left a residue."""
    text = "where X is the number of cards in your hand"
    rec = {
        "name": "Zzyx Test Goader",
        "triggers": [
            {
                "mode": "Attacks",
                "valid_card": {"type": "SelfRef"},
                "description": (
                    "Whenever ~ attacks, tap target creature, then it gets +X/+0 "
                    f"until end of turn, {text}."
                ),
                "execute": {
                    "effect": {
                        "type": "SetTapState",
                        "target": {"type": "Typed", "type_filters": ["Creature"]},
                    },
                    "sub_ability": {
                        "effect": {
                            "type": "Unimplemented",
                            "name": "where_x_binding",
                            "description": text,
                        }
                    },
                },
            }
        ],
    }
    assert correct_misparsed_shapes(rec) is rec


_MUSCLE = (
    "Whenever ~ attacks or blocks, it gets +X/+X until end of turn, where X is the "
    "greatest power and/or toughness among other creatures you control."
)
_CUDGELS = (
    "{2}: Until end of turn, equipped creature gets +X/+0, where X is the number "
    "of times this ability has resolved this turn."
)
_VELUKAN = (
    "Whenever ~ attacks or blocks, roll a six-sided die. ~ gets +X/+0 until end of "
    "turn, where X is the result minus 1."
)
_RIPPER = (
    "Whenever ~ or equipped creature attacks, you get {E} , then it gets +X/+X "
    "until end of turn, where X is the amount of {E} you have."
)


@pytest.mark.parametrize(
    ("line", "recipient", "amounts"),
    [
        (_MUSCLE, "it", ("+X", "+X")),
        (_CUDGELS, "attached", ("+X", "+0")),
        (_VELUKAN, "self", ("+X", "+0")),
        (_RIPPER, "it", ("+X", "+X")),
        ("Those creatures get +1/+1 until end of turn", "those", ("+1", "+1")),
        (
            "Target creature gets -X/-X until end of turn, where X is its toughness",
            "target",
            ("-X", "-X"),
        ),
    ],
)
def test_parked_pump_grammar(line, recipient, amounts):
    from mtg_utils._card_ir.clause_grammar import parked_pump

    pump = parked_pump(line)
    assert pump is not None
    assert pump.subject.recipient == recipient
    assert (pump.power, pump.toughness) == amounts
    assert pump.until_end_of_turn


@pytest.mark.parametrize(
    "line",
    [
        # a pump that also grants: more than a pump
        "it gets +2/+0 and gains haste until end of turn",
        # a subject the grammar doesn't read
        "That player's creature gets -X/-X until end of turn, where X is its toughness",
        # a condition on the pump: the condition is what phase parked
        "if your team controls another Warrior, ~ gets +1/+1 until end of turn",
        # no pump at all
        "Whenever ~ attacks, it connives X, where X is the amount of damage",
    ],
)
def test_parked_pump_grammar_reads_a_bare_pump_only(line):
    from mtg_utils._card_ir.clause_grammar import parked_pump

    assert parked_pump(line) is None


# ── Four targeted shrinks: a parked targeted pump, a parked static pump by an X,
# a pump typed on a player (ADR-0070's amendment "four targeted shrinks get their
# links") ──────────────────────────────────────────────────────────────────────

_UP_TO_ONE_TARGET = {"min": 0, "max": {"type": "Fixed", "value": 1}}
_A_TARGET_CREATURE = {
    "type": "Typed",
    "type_filters": ["Creature"],
    "controller": None,
    "properties": [],
}


@pytest.mark.retirement_canary
def test_parked_targeted_pump_canary():
    """Foul Renewal's "Target creature gets -X/-X until end of turn, where X is
    the toughness of the card returned this way": phase leaves only the
    binding. The stage writes the pump on a targeted creature, the X bare."""
    (rec,) = test_phase_records("Foul Renewal")
    path = ("abilities", 0, "sub_ability")
    parked = _at(rec, path)["effect"]
    assert parked.get("name") == "where_x_binding", (
        "misparsed_shapes parked pump (a targeted creature): RETIRE-READY — "
        "phase types Foul Renewal's pump. Once no residue reads as a targeted "
        "pump, delete the target arm of _pump_target, clause_grammar."
        "target_subject's use in parked_pump and this canary."
    )
    body = _at(correct_misparsed_shapes(rec), path)
    assert body["effect"] == {
        "type": "Pump",
        "power": {"type": "Variable", "value": "-X"},
        "toughness": {"type": "Variable", "value": "-X"},
        "target": _A_TARGET_CREATURE,
    }
    assert body["duration"] == "UntilEndOfTurn"
    assert "multi_target" not in body


def _x(sign: int) -> dict:
    ref = {"type": "Ref", "qty": {"type": "Variable", "name": "X"}}
    return ref if sign > 0 else {"type": "Multiply", "factor": -1, "inner": ref}


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "mods"),
    [
        # "Enchanted creature gets -X/-X, where X is the number of creature
        # cards in its controller's graveyard."
        (
            "Death's Approach",
            [
                {"type": "AddDynamicPower", "value": _x(-1)},
                {"type": "AddDynamicToughness", "value": _x(-1)},
            ],
        ),
        # "Enchanted creature gets -X/-0, where X is the number of cards in its
        # controller's graveyard.": no modification for the 0 (Fear of Death's)
        ("Disturbing Conversion", [{"type": "AddDynamicPower", "value": _x(-1)}]),
    ],
)
def test_parked_static_pump_canary(name, mods):
    """A static pump by an X phase's static parser fails on: the stage writes
    the ``Continuous`` static on the enchanted creature, the X bare."""
    (rec,) = test_phase_records(name)
    parked = [
        b
        for b in rec.get("abilities") or ()
        if (b.get("effect") or {}).get("name") == "static_structure"
    ]
    assert parked, (
        f"misparsed_shapes parked static pump: RETIRE-READY — phase types "
        f"{name}'s static. Once no parked line reads as one, delete "
        "_parked_static_pump, clause_grammar.static_pump_line and this canary."
    )
    fixed = correct_misparsed_shapes(rec)
    static = fixed["static_abilities"][-1]
    assert static["mode"] == "Continuous"
    assert static["affected"] == {
        "type": "Typed",
        "type_filters": ["Creature"],
        "controller": None,
        "properties": [{"type": "EnchantedBy"}],
    }
    assert static["modifications"] == mods
    assert not any(
        (b.get("effect") or {}).get("name") == "static_structure"
        for b in fixed.get("abilities") or ()
    )
    assert test_signals(name) is not None


@pytest.mark.retirement_canary
def test_player_target_pump_canary():
    """Dark Salvation's "then up to one target creature gets -1/-1 until end
    of turn for each Zombie that player controls" is typed as the pump alone
    on a bare ``Player`` target. The stage writes the creature target."""
    (rec,) = test_phase_records("Dark Salvation")
    pump = rec["abilities"][0]["effect"]
    assert pump["target"] == {"type": "Player"}, (
        "misparsed_shapes pump typed on a player: RETIRE-READY — phase types "
        "Dark Salvation's target. Once no Pump targets a bare Player, delete "
        "_player_target_pumps, clause_grammar.pumped_subject and this canary."
    )
    body = correct_misparsed_shapes(rec)["abilities"][0]
    assert body["effect"]["type"] == "Pump"
    assert body["effect"]["target"] == _A_TARGET_CREATURE
    assert body["effect"]["toughness"] == pump["toughness"]
    assert body["multi_target"] == _UP_TO_ONE_TARGET


@pytest.mark.retirement_canary
def test_die_result_counters_canary():
    """Attempted Murder's "For each even result, put two -1/-1 counters on that
    creature", after a roll phase types with no results: the stage writes the
    counters on the targeted creature, counted by the dice's own count (the
    coordinator's G141: a count of no fixed size); the token half stays
    parked."""
    (rec,) = test_phase_records("Attempted Murder")
    chain = _chain_effects(rec["abilities"][0])
    roll, parked = chain[1], chain[2]
    assert roll["type"] == "RollDie"
    assert not roll["results"]
    assert parked.get("name") == "unparsed_quantity", (
        "misparsed_shapes die-result counters: RETIRE-READY — phase types "
        "Attempted Murder's counters. Once no residue reads as one, delete "
        "_die_result_counters, clause_grammar.die_result_counters and this canary."
    )
    fixed = _chain_effects(correct_misparsed_shapes(rec)["abilities"][0])
    assert fixed[2] == {
        "type": "PutCounter",
        "count": roll["count"],
        "counter_type": "M1M1",
        "target": {"type": "ParentTarget"},
    }
    assert fixed[3]["type"] == "Unimplemented"


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "at", "typed"),
    [
        # "{T}: A player of your choice adds {C}."
        (
            "Victory Chimes",
            0,
            {
                "type": "Mana",
                "produced": {
                    "type": "Colorless",
                    "count": {"type": "Fixed", "value": 1},
                },
                "target": {"role": "Recipient", "recipient": {"type": "Player"}},
            },
        ),
        # "{T}: Add one mana of a chosen color."
        (
            "Desert Cenote",
            2,
            {
                "type": "Mana",
                "produced": {
                    "type": "ChosenColor",
                    "count": {"type": "Fixed", "value": 1},
                },
            },
        ),
    ],
)
def test_parked_typed_add_canary(name, at, typed):
    """An add phase parks in a form it types elsewhere: the stage writes
    phase's own ``Mana`` (``Colorless``, ``ChosenColor``; a player the card's
    controller picks as the ``Player`` recipient)."""
    (rec,) = test_phase_records(name)
    effect = rec["abilities"][at]["effect"]
    assert effect.get("type") == "Unimplemented", (
        f"misparsed_shapes parked typed add: RETIRE-READY — phase types {name}'s "
        "add. Once no residue reads as one, delete _parked_typed_adds, "
        "clause_grammar.parked_mana's form and this canary."
    )
    fixed = correct_misparsed_shapes(rec)["abilities"][at]["effect"]
    assert fixed == typed


@pytest.mark.parametrize(
    ("line", "kind"),
    [
        ("For each even result, put two -1/-1 counters on that creature", "M1M1"),
        ("For each odd result, put a +1/+1 counter on that creature.", "P1P1"),
        # synthetic lines: another object, another instruction
        ("For each even result, put a +1/+1 counter on ~", None),
        ("For each odd result, put a +1/+1 counter on a creature of your choice", None),
        ("For each odd result, create a 1/2 blue Bird creature token", None),
    ],
)
def test_die_result_counters_grammar(line, kind):
    from mtg_utils._card_ir.clause_grammar import die_result_counters

    assert die_result_counters(line) == kind


@pytest.mark.parametrize(
    ("line", "amounts"),
    [
        (
            (
                "Static pattern matched but line failed static parser: Enchanted "
                "creature gets -X/-X, where X is the number of creature cards in "
                "its controller's graveyard."
            ),
            ("-X", "-X"),
        ),
        ("Equipped creature gets +X/+0, where X is the number of Zzyx", ("+X", "+0")),
    ],
)
def test_static_pump_line_grammar(line, amounts):
    from mtg_utils._card_ir.clause_grammar import static_pump_line

    pump = static_pump_line(line)
    assert pump is not None
    assert pump.subject.recipient == "attached"
    assert (pump.power, pump.toughness) == amounts
    assert not pump.until_end_of_turn


@pytest.mark.parametrize(
    "line",
    [
        # synthetic lines: a lead before the subject, a fixed amount phase
        # types itself, a duration, a group, a grant beside it
        "For each Zzyx you control, enchanted creature gets +1/+1.",
        "Enchanted creature gets -2/-2.",
        "Enchanted creature gets -X/-X until end of turn, where X is the Zzyx",
        "Creatures you control get +X/+0, where X is the number of Zzyx",
        "Enchanted creature gets +X/+0 and has flying, where X is the Zzyx",
    ],
)
def test_static_pump_line_grammar_reads_a_bare_static_pump_only(line):
    from mtg_utils._card_ir.clause_grammar import static_pump_line

    assert static_pump_line(line) is None


@pytest.mark.parametrize(
    ("line", "up_to"),
    [
        (
            (
                "Target player creates X 2/2 black Zombie creature tokens, then up "
                "to one target creature gets -1/-1 until end of turn for each "
                "Zombie that player controls."
            ),
            True,
        ),
        ("Target creature gets -2/-2 until end of turn.", False),
    ],
)
def test_pumped_subject_grammar(line, up_to):
    from mtg_utils._card_ir.clause_grammar import pumped_subject

    who = pumped_subject(line)
    assert who is not None
    assert who.recipient == "target"
    assert who.up_to is up_to


# ── A perpetual pump, or a pump as a clause's second instruction ───────────────

_UP_TO_ONE = {"min": 0, "max": {"type": "Fixed", "value": 1}}


def _plus(power: int, toughness: int, keywords: list[str] | None = None) -> dict:
    mod: dict = {
        "kind": "ModifyPowerToughness",
        "power": {"type": "Fixed", "value": power},
        "toughness": {"type": "Fixed", "value": toughness},
    }
    if keywords:
        mod["keywords"] = keywords
    return mod


def _typed(types: list, controller: str | None = None) -> dict:
    return {
        "type": "Typed",
        "type_filters": types,
        "controller": controller,
        "properties": [],
    }


_TRIGGER = ("triggers", 0, "execute")


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "path", "pumps", "residue_at"),
    [
        # (card, where the residue sits, each (path, target) the perpetual
        # change is written at, where the residue sits after — None: replaced)
        # "Those creatures perpetually get +2/+0", after a mass damage
        (
            "Chaos Balor",
            (*_TRIGGER, "mode_abilities", 2, "sub_ability"),
            [((), {"type": "TrackedSet", "id": 0})],
            None,
        ),
        # "~ and that creature perpetually get +1/+1": the card itself, and the
        # creature whose entering triggered it
        (
            "Leaf-Leap Guide",
            _TRIGGER,
            [((), {"type": "Any"}), (("sub_ability",), {"type": "TriggeringSource"})],
            None,
        ),
        # a quoted ability beside the change: the residue keeps it
        (
            "Sewer Plague",
            ("abilities", 0),
            [(("sub_ability",), _typed(["Creature"], "Opponent"))],
            (),
        ),
        # "~ and that Dragon card each …": the sought card is no pump
        (
            "Darigaaz's Whelp",
            ("triggers", 1, "execute", "sub_ability"),
            [(("sub_ability",), {"type": "Any"})],
            (),
        ),
        # "Untap up to one target Elf. That Elf and a random Elf creature card
        # in your hand …": the untapped Elf, ahead of the residue
        (
            "Freyalise, Skyshroud Partisan",
            ("abilities", 0, "sub_ability"),
            [((), {"type": "ParentTarget"})],
            ("sub_ability",),
        ),
        # a pump as the clause's second instruction: after the return it names
        (
            "Benalish Partisan",
            (*_TRIGGER, "sub_ability"),
            [(("sub_ability",), {"type": "SelfRef"})],
            (),
        ),
        (
            "Managorger Phoenix",
            (*_TRIGGER, "sub_ability"),
            [(("sub_ability",), {"type": "ParentTarget"})],
            (),
        ),
        (
            "Hurkyl's Prodigy",
            ("triggers", 1, "execute", "sub_ability"),
            [(("sub_ability",), {"type": "SelfRef"})],
            (),
        ),
        # a grant the grammar can't read whole ("and gains reach, trample, and
        # ward {2}"): the residue keeps it
        (
            "Wilson, Majestic Bear",
            ("abilities", 0),
            [(("sub_ability",), _typed(["Creature"], "You"))],
            (),
        ),
    ],
    ids=lambda case: case if isinstance(case, str) else "",
)
def test_parked_perpetual_pump_canary(name, path, pumps, residue_at):
    """A perpetual pump phase parks, on a creature on the battlefield, is
    written as phase's ``ApplyPerpetual`` change on the target phase writes for
    those words; a residue that holds more than the pump (another instruction,
    a quoted ability, cards) stays beside it. The face still loads."""
    (rec,) = test_phase_records(name)
    parked = _at(rec, path)["effect"]
    assert parked.get("type") == "Unimplemented", (
        f"misparsed_shapes perpetual pump: RETIRE-READY — phase types {name}'s "
        "perpetual pump. Once no residue reads as one, delete the perpetual "
        "rows' arms, clause_grammar.split_pump and this canary."
    )
    after = _at(correct_misparsed_shapes(rec), path)
    for at, target in pumps:
        effect = _at(after, at)["effect"]
        assert effect["type"] == "ApplyPerpetual"
        assert effect["target"] == target
        assert effect["modification"]["kind"] == "ModifyPowerToughness"
    if residue_at is None:
        assert "Unimplemented" not in str(after)
    else:
        assert _at(after, residue_at)["effect"] == parked
    assert test_signals(name), f"{name} builds no tree after the rewrite"


def test_a_targeted_perpetual_pump_keeps_its_grant_and_up_to():
    """ "Up to one target Soldier perpetually gets +1/+1 and gains flying" (By
    Elspeth's Command's first mode): phase's change carries the keywords beside
    the power and toughness (Jaheira, Stirring Harper's "+1/+0 and gains
    haste"), and "up to one" is the body's ``multi_target``."""
    (rec,) = test_phase_records("By Elspeth's Command")
    path = (*_TRIGGER, "mode_abilities", 0)
    assert _at(rec, path)["effect"]["type"] == "Unimplemented"
    body = _at(correct_misparsed_shapes(rec), path)
    assert body["effect"] == {
        "type": "ApplyPerpetual",
        "target": _typed([{"Subtype": "Soldier"}]),
        "modification": _plus(1, 1, ["Flying"]),
    }
    assert body["multi_target"] == _UP_TO_ONE
    # the second mode's "It" is a card chosen from your hand: no pump
    second = (*_TRIGGER, "mode_abilities", 1, "sub_ability")
    assert _at(correct_misparsed_shapes(rec), second)["effect"]["type"] == (
        "Unimplemented"
    )


@pytest.mark.retirement_canary
def test_second_verb_pump_canary():
    """ "Draw X cards and the chosen creatures get +X/+X and gain trample"
    (Spry and Mighty): the pump is typed after the residue, which keeps the
    draw and the grant, on the creatures the ``TargetOnly`` chose."""
    (rec,) = test_phase_records("Spry and Mighty")
    path = ("abilities", 0, "sub_ability")
    parked = _at(rec, path)["effect"]
    assert parked.get("type") == "Unimplemented", (
        "misparsed_shapes second-verb pump: RETIRE-READY — phase types Spry and "
        "Mighty's pump. Delete the second-verb arm and this canary."
    )
    after = _at(correct_misparsed_shapes(rec), path)
    assert after["effect"] == parked
    assert after["sub_ability"]["effect"] == {
        "type": "Pump",
        "power": {"type": "Variable", "value": "X"},
        "toughness": {"type": "Variable", "value": "X"},
        "target": {"type": "ParentTarget"},
    }
    assert after["sub_ability"]["duration"] == "UntilEndOfTurn"
    assert ("effect_boost", "you", "") in {
        (s.key, s.scope, s.subject) for s in test_signals("Spry and Mighty")
    }


@pytest.mark.retirement_canary
def test_static_pump_line_canary():
    """ "Equipped creature gets +2/+1 and has \"{T}, Unattach ~: Destroy target
    creature.\"" (Heartseeker), parked whole: the pump is phase's static over the
    equipped creature (Bonesplitter's), the residue stays for the granted
    ability."""
    (rec,) = test_phase_records("Heartseeker")
    parked = rec["abilities"][1]["effect"]
    assert parked.get("type") == "Unimplemented", (
        "misparsed_shapes static pump line: RETIRE-READY — phase types "
        "Heartseeker's static. Delete the static-line arm and this canary."
    )
    after = correct_misparsed_shapes(rec)
    assert after["abilities"][1]["effect"] == parked
    (static,) = after["static_abilities"]
    assert static["affected"]["properties"] == [{"type": "EquippedBy"}]
    assert static["modifications"] == [
        {"type": "AddPower", "value": 2},
        {"type": "AddToughness", "value": 1},
    ]
    assert ("voltron_makers", "you", "pump") in {
        (s.key, s.scope, s.subject) for s in test_signals("Heartseeker")
    }


def _team(subtype: str | None = None, properties: list | None = None) -> dict:
    types: list = ["Creature"]
    if subtype:
        types.append({"Subtype": subtype})
    return {
        "type": "Typed",
        "type_filters": types,
        "controller": "You",
        "properties": properties or [],
    }


_ANOTHER = {"type": "Another"}


def _owned(types: list, *properties: dict) -> dict:
    return {
        "type": "Typed",
        "type_filters": types,
        "controller": None,
        "properties": [{"type": "Owned", "controller": "You"}, *properties],
    }


_TRIGGER_1 = ("triggers", 1, "execute")


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "path", "targets", "amounts"),
    [
        # "All creature cards you own with mana value 2 or less perpetually get
        # +1/+0": your permanents of them too
        (
            "Naktamun Shines Again",
            ("triggers", 0, "execute"),
            [
                _owned(
                    ["Creature"],
                    {
                        "type": "Cmc",
                        "comparator": "LE",
                        "value": {"type": "Fixed", "value": 2},
                    },
                )
            ],
            (1, 0),
        ),
        # "all artifact creature cards and Spacecraft cards you own": one
        # population per conjunct, in each of its two triggers
        *(
            (
                "Network Marauder",
                path,
                [_owned(["Artifact", "Creature"]), _owned([{"Subtype": "Spacecraft"}])],
                (1, 1),
            )
            for path in (("triggers", 0, "execute"), _TRIGGER_1)
        ),
        # "all cards you own named Unbreakable Remnant"
        (
            "Unbreakable Remnant",
            ("triggers", 0, "execute"),
            [_owned([], {"type": "Named", "name": "Unbreakable Remnant"})],
            (1, 1),
        ),
    ],
)
def test_parked_perpetual_owned_team_pump_canary(name, path, targets, amounts):
    """A perpetual boost phase parks over every card you own also reaches your
    permanents of those cards on the battlefield: that half is written as the
    team pump with no end date the group row writes (``PumpAll`` lasting
    ``Permanent``) over your owned permanents of the cards, and the residue stays
    for the cards in every other zone (``card_boost|you|everywhere``)."""
    (rec,) = test_phase_records(name)
    parked = _at(rec, path)["effect"]
    assert parked == {
        **parked,
        "type": "Unimplemented",
        "name": "perpetual_modify_pt",
    }, (
        f"misparsed_shapes perpetual owned-team pump: RETIRE-READY — phase types "
        f"{name}'s perpetual boost. Once no residue reads as one, delete "
        "_perpetual_team_split's owned arm and this canary."
    )
    after = _at(correct_misparsed_shapes(rec), path)
    assert after["effect"] == parked
    body = after["sub_ability"]
    for target in targets:
        assert body["effect"] == {
            "type": "PumpAll",
            "power": {"type": "Fixed", "value": amounts[0]},
            "toughness": {"type": "Fixed", "value": amounts[1]},
            "target": target,
        }
        assert body["duration"] == "Permanent"
        body = body["sub_ability"]
    idents = {(s.key, s.scope, s.subject) for s in test_signals(name)}
    assert ("effect_boost", "you", "") in idents
    assert ("boosts_others", "you", "effect") in idents


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "target", "kept"),
    [
        # "creatures you control perpetually get +1/+1": the group alone
        ("Legion of Clay", _team(), False),
        # a group beside cards in a hand, a library or a graveyard: the residue
        # stays for the cards (``card_boost``)
        ("Arming Gala", _team(), True),
        ("Lae'zel, Primal Warrior", _team(properties=[_ANOTHER]), True),
        (
            "Coalition Construct",
            _team(properties=[_ANOTHER, {"type": "IsChosenCreatureType"}]),
            True,
        ),
        ("Stalwart Speartail", _team("Dinosaur", [_ANOTHER]), True),
    ],
)
def test_parked_perpetual_team_pump_canary(name, target, kept):
    """Dan's ruling (2026-11-25): a perpetual boost phase parks over a group of
    your creatures on the battlefield is written as a team pump with no end date
    — phase's ``PumpAll`` lasting ``Permanent`` — since phase writes no perpetual
    change over a population on the battlefield. The face still loads."""
    (rec,) = test_phase_records(name)
    path = ("triggers", 0, "execute")
    parked = _at(rec, path)["effect"]
    assert parked == {
        **parked,
        "type": "Unimplemented",
        "name": "perpetual_modify_pt",
    }, (
        f"misparsed_shapes perpetual team pump: RETIRE-READY — phase types "
        f"{name}'s perpetual boost. Once no residue reads as one, delete "
        "_perpetual_team_split and this canary."
    )
    after = _at(correct_misparsed_shapes(rec), path)
    pump = after["sub_ability"] if kept else after
    assert pump["effect"] == {
        "type": "PumpAll",
        "power": {"type": "Fixed", "value": 1},
        "toughness": {"type": "Fixed", "value": 1},
        "target": target,
    }
    assert pump["duration"] == "Permanent"
    if kept:
        assert after["effect"] == parked
    assert ("effect_boost", "you", "") in {
        (s.key, s.scope, s.subject) for s in test_signals(name)
    }


@pytest.mark.parametrize(
    "name", ["Legion of Clay", "Arming Gala", "Lae'zel, Primal Warrior"]
)
def test_a_perpetual_boost_to_your_team_reads_as_a_team_boost(name):
    """A boost of your other creatures (ADR-0065): never the card growing itself
    from that clause."""
    idents = {(s.key, s.scope, s.subject) for s in test_signals(name)}
    assert ("team_boost_or_grant", "you", "pump") in idents
    assert ("effect_boost", "you", "") in idents
    assert ("boosts_others", "you", "effect") in idents
    assert not any(k == "self_boost" for k, _s, _sub in idents)


@pytest.mark.retirement_canary
def test_verb_list_pump_canary():
    """ "Until end of turn, target creature becomes black, gets +1/-1, and gains
    \"{B}: Regenerate ~.\"" (Defiling Tears): phase parks the verbs and drops
    the target. The pump is typed on the target the description names, as phase
    types Lash of Malice's "+2/-2", ahead of the residue, which keeps the colour
    change and the granted ability."""
    (rec,) = test_phase_records("Defiling Tears")
    parked = rec["abilities"][0]["effect"]
    assert parked.get("type") == "Unimplemented", (
        "misparsed_shapes verb-list pump: RETIRE-READY — phase types Defiling "
        "Tears. Delete _verb_list_split, clause_grammar.verb_list_pump and this "
        "canary."
    )
    body = correct_misparsed_shapes(rec)["abilities"][0]
    assert body["effect"] == {
        "type": "Pump",
        "power": {"type": "Fixed", "value": 1},
        "toughness": {"type": "Fixed", "value": -1},
        "target": _typed(["Creature"]),
    }
    assert body["duration"] == "UntilEndOfTurn"
    assert body["sub_ability"]["effect"] == parked


def test_a_raise_and_a_shrink_reads_as_both():
    """Defiling Tears's "+1/-1" reads as Lash of Malice's "+2/-2" does: a pump
    of one creature a spell targets and a shrink (Dan's ruling, 2026-11-25;
    ADR-0065's ``boosts_others|you|target_spell``)."""
    want = {
        ("effect_boost", "you", ""),
        ("boosts_others", "you", "effect"),
        ("boosts_others", "you", "target_spell"),
        ("debuff_makers", "any", ""),
    }
    for name in ("Defiling Tears", "Lash of Malice"):
        idents = {(s.key, s.scope, s.subject) for s in test_signals(name)}
        assert want <= idents, name


@pytest.mark.parametrize(
    "name",
    [
        # "a creature of your choice an opponent controls": chosen, not
        # targeted, and phase's typed filter is a target
        "Alora, Cheerful Thief",
        # off the battlefield: "Creature cards in your graveyard" — read in place
        # by ``card_boost`` (``crosswalk.perpetual.card_boost_zones``)
        "Feed the Bog",
        # "… if it has the same name as …": the condition is what phase parked
        "Mace of Disruption",
    ],
)
def test_a_pump_with_no_faithful_typed_form_stays_parked(name):
    (rec,) = test_phase_records(name)
    assert correct_misparsed_shapes(rec) is rec


@pytest.mark.parametrize(
    "lead",
    [
        "return ~ to its owner's hand",
        "exile ~",
        "sacrifice it",
    ],
)
def test_an_it_after_a_lead_that_moves_the_card_away_stays_parked(lead):
    """ "<lead> and it perpetually gets +1/+1": the card the lead took off the
    battlefield is no pump (``clause_grammar.lead_object``)."""
    text = f"{lead} and it perpetually gets +1/+1"
    rec = {
        "name": "Zzyx Test Wanderer",
        "card_type": {"core_types": ["Creature"], "subtypes": []},
        "triggers": [
            {
                "mode": "Attacks",
                "valid_card": {"type": "SelfRef"},
                "trigger_zones": ["Battlefield"],
                "description": f"Whenever ~ attacks, {text}.",
                "execute": {
                    "effect": {
                        "type": "Unimplemented",
                        "name": "perpetual_modify_pt",
                        "description": text,
                    }
                },
            }
        ],
    }
    assert correct_misparsed_shapes(rec) is rec


@pytest.mark.parametrize(
    ("line", "lead", "recipients", "perpetual", "keywords", "rider"),
    [
        (
            (
                "return ~ from your graveyard to the battlefield tapped and it "
                "perpetually gets +1/+0"
            ),
            "return ~ from your graveyard to the battlefield tapped",
            ("it",),
            True,
            (),
            False,
        ),
        (
            "draw X cards and the chosen creatures get +X/+X and gain trample",
            "draw X cards",
            ("chosen",),
            False,
            ("trample",),
            False,
        ),
        (
            "~ and that creature perpetually get +1/+1",
            "",
            ("self", "that"),
            True,
            (),
            False,
        ),
        (
            "That Elf and a random Elf creature card in your hand perpetually get +1/+1",
            "",
            ("that", None),
            True,
            (),
            False,
        ),
        (
            "Up to one target Soldier perpetually gets +1/+1 and gains flying",
            "",
            ("target",),
            True,
            ("flying",),
            False,
        ),
        (
            (
                'Equipped creature gets +2/+1 and has "{T}, Unattach ~: Destroy '
                'target creature."'
            ),
            "",
            ("attached",),
            False,
            (),
            True,
        ),
    ],
)
def test_split_pump_grammar(line, lead, recipients, perpetual, keywords, rider):
    from mtg_utils._card_ir.clause_grammar import split_pump

    pump = split_pump(line)
    assert pump is not None
    assert pump.lead == lead
    assert tuple(s.recipient if s else None for s in pump.subjects) == recipients
    assert pump.perpetual is perpetual
    assert pump.keywords == keywords
    assert bool(pump.rider) is rider


@pytest.mark.parametrize(
    "line",
    [
        # a condition on the pump
        "it perpetually gets +1/+0 if it has the same name as another creature",
        # a verb list whose subject phase dropped
        'become black, gets +1/-1, and gains "{B}: Regenerate ~."',
        # the pump after another verb of the same subject
        "It perpetually gains trample and gets +X/+X, where X is ~'s power",
    ],
)
def test_split_pump_grammar_reads_no_conditioned_or_subjectless_pump(line):
    from mtg_utils._card_ir.clause_grammar import split_pump

    assert split_pump(line) is None


@pytest.mark.parametrize(
    ("lead", "who", "place"),
    [
        ("return ~ from your graveyard to the battlefield tapped", "self", "returned"),
        ("return it to the battlefield", "it", "returned"),
        ("return ~ to its owner's hand", "self", "away"),
        ("exile ~", "self", "away"),
        ("sacrifice it", "it", "away"),
        ("~ can't be blocked this turn", "self", "unmoved"),
    ],
)
def test_lead_object_grammar(lead, who, place):
    from mtg_utils._card_ir.clause_grammar import lead_object

    read = lead_object(lead)
    assert read is not None
    assert (read.who, read.place) == (who, place)


def test_lead_object_grammar_reads_no_other_lead():
    from mtg_utils._card_ir.clause_grammar import lead_object

    assert lead_object("draw X cards") is None


@pytest.mark.parametrize(
    "name",
    [
        "Akrasan Squire",  # exalted (CR 702.83a)
        "Accorder Paladin",  # battle cry (CR 702.91a)
        "Samurai of the Pale Curtain",  # bushido 1 (CR 702.45a)
    ],
)
def test_keyword_pump_duration_is_the_engine_default_written_out(name):
    """Phase's intended shape, not a misparse (vetting-2026-11-27): phase
    expands exalted, battle cry and bushido into their trigger with no
    ``duration``, and its engine resolves a pump with none as until end of turn
    (``pump::resolve``). The row writes that default out, as phase writes it
    for the same pump printed (Glaze Fiend), because ``effect_boost`` reads a
    timed pump only: without it 51 of the 89 cards with one of the keywords lose
    ``effect_boost|you|`` and ``boosts_others|you|effect`` (measured
    2026-11-27). It never retires."""
    (rec,) = test_phase_records(name)
    bodies = [t["execute"] for t in rec["triggers"]]
    assert any(b["duration"] is None for b in bodies)
    after = correct_misparsed_shapes(rec)
    assert all(t["execute"]["duration"] == "UntilEndOfTurn" for t in after["triggers"])
    assert all(t["execute"]["duration"] is None for t in rec["triggers"])


def test_keyword_pump_duration_leaves_a_printed_pump_alone():
    """Glaze Fiend's printed pump already carries its duration, and a face
    without one of the keywords is never rewritten."""
    (rec,) = test_phase_records("Glaze Fiend")
    assert correct_misparsed_shapes(rec) is rec


@pytest.mark.retirement_canary
def test_paid_then_it_canary():
    """ "Whenever ~ attacks, you may pay {E}{E}. If you do, put a +1/+1 counter on
    it" (Thriving Rhino): phase writes the counter on ``ParentTarget`` after only
    a ``PayCost``, which names no object; in a trigger that watches only the
    card, the "it" is the card."""
    (rec,) = test_phase_records("Thriving Rhino")
    attack = next(t for t in rec["triggers"] if t["mode"] == "Attacks")
    counter = attack["execute"]["sub_ability"]["effect"]
    assert counter["target"] == {"type": "ParentTarget"}, (
        "misparsed_shapes paid-then-it: RETIRE-READY — phase binds Thriving "
        "Rhino's 'it'. Delete _paid_then_it_bodies and this canary."
    )
    after = correct_misparsed_shapes(rec)
    fixed = next(t for t in after["triggers"] if t["mode"] == "Attacks")
    assert fixed["execute"]["sub_ability"]["effect"]["target"] == {"type": "SelfRef"}
    assert ("self_boost", "you", "counters") in {
        (s.key, s.scope, s.subject) for s in test_signals("Thriving Rhino")
    }


@pytest.mark.retirement_canary
def test_heroic_it_canary():
    """Heroic's "Whenever you cast a spell that targets ~, put a +1/+1 counter on
    it" (Fabled Hero): phase writes the counter on ``TriggeringSource``, the
    spell; the spell targets the card, and a counter goes on a permanent."""
    (rec,) = test_phase_records("Fabled Hero")
    (trig,) = rec["triggers"]
    assert trig["execute"]["effect"]["target"] == {"type": "TriggeringSource"}, (
        "misparsed_shapes heroic it: RETIRE-READY — phase binds Fabled Hero's "
        "'it'. Delete _heroic_it_effects and this canary."
    )
    (fixed,) = correct_misparsed_shapes(rec)["triggers"]
    assert fixed["execute"]["effect"]["target"] == {"type": "SelfRef"}


@pytest.mark.retirement_canary
def test_aura_self_pump_canary():
    """Paroxysm's "Otherwise, it gets +3/+3 until end of turn" (an Aura's upkeep
    trigger) is written on ``SelfRef``; a noncreature permanent has no power or
    toughness (CR 208.3), so it is the enchanted creature."""
    (rec,) = test_phase_records("Paroxysm")
    pump = rec["triggers"][0]["execute"]["sub_ability"]["else_ability"]["effect"]
    assert pump["target"] == {"type": "SelfRef"}, (
        "misparsed_shapes Aura self pump: RETIRE-READY — phase writes Paroxysm's "
        "pump on the enchanted creature. Delete _aura_self_pumps and this canary."
    )
    after = correct_misparsed_shapes(rec)
    fixed = after["triggers"][0]["execute"]["sub_ability"]["else_ability"]["effect"]
    assert fixed["target"]["properties"] == [{"type": "EnchantedBy"}]
    idents = {(s.key, s.scope, s.subject) for s in test_signals("Paroxysm")}
    assert ("effect_boost", "you", "") in idents
    assert not any(k == "self_boost" for k, _s, _sub in idents)


@pytest.mark.parametrize(
    ("line", "subjects", "amounts"),
    [
        (
            "Creature cards in your graveyard perpetually get +1/+1",
            [("cards", ("Graveyard",), False, "all")],
            ("+1", "+1"),
        ),
        (
            "creature cards in your hand, library, and graveyard perpetually get +1/+1",
            [("cards", ("Hand", "Library", "Graveyard"), False, "all")],
            ("+1", "+1"),
        ),
        (
            (
                "a random creature card in your hand perpetually gets +X/+X, where "
                "X is the amount of life you gained"
            ),
            [("cards", ("Hand",), False, "random")],
            ("+X", "+X"),
        ),
        (
            "the topmost creature card in your library perpetually gets +1/+1",
            [("cards", ("Library",), False, "topmost")],
            ("+1", "+1"),
        ),
        (
            "all artifact creature cards and Spacecraft cards you own perpetually get +1/+1",
            [("cards", (), True, "all"), ("cards", (), True, "all")],
            ("+1", "+1"),
        ),
        (
            (
                "other Dinosaurs you control and Dinosaur cards in your hand and "
                "library perpetually get +1/+1"
            ),
            [("group", "Dinosaur"), ("cards", ("Hand", "Library"), False, "all")],
            ("+1", "+1"),
        ),
        (
            "~ and that Dragon card each perpetually get +1/+1",
            [("self",), ("anaphor", "that")],
            ("+1", "+1"),
        ),
        (
            "It perpetually gains trample and gets +X/+X, where X is ~'s power",
            [("it",)],
            ("+X", "+X"),
        ),
        (
            "Those duplicates perpetually get +X/+X",
            [("anaphor", "duplicate")],
            ("+X", "+X"),
        ),
        # a group's "each" / "all" picks nothing out of it
        (
            "all creatures you control perpetually get +1/+1",
            [("group", None)],
            ("+1", "+1"),
        ),
        (
            "each other Elf you control perpetually gets +1/+1",
            [("group", "Elf")],
            ("+1", "+1"),
        ),
    ],
)
def test_perpetual_change_grammar(line, subjects, amounts):
    from mtg_utils._card_ir.clause_grammar import (
        CardAnaphor,
        CardGroup,
        perpetual_change,
    )

    change = perpetual_change(line)
    assert change is not None
    read = []
    for s in change.subjects:
        if isinstance(s, CardGroup):
            read.append(("cards", s.zones, s.owned, s.pick))
        elif isinstance(s, CardAnaphor):
            read.append(("anaphor", s.word))
        elif s.recipient == "group":
            read.append(("group", s.subtype))
        else:
            read.append((s.recipient,))
    assert read == subjects
    assert (change.power, change.toughness) == amounts


@pytest.mark.parametrize(
    "line",
    [
        # a condition on the change
        (
            "it perpetually gets +1/+0 if it has the same name as another creature "
            "you control or a creature card in your graveyard"
        ),
        # the change is the quoted ability's, not the clause's
        '~ perpetually gains "Enchanted creature gets -1/-1."',
        # an instruction before the subject
        "~ can't be blocked this turn and it perpetually gets +2/+0",
        # a zone list this grammar can't place
        "library, and graveyard perpetually get +1/+1",
    ],
)
def test_perpetual_change_grammar_reads_no_other_clause(line):
    from mtg_utils._card_ir.clause_grammar import perpetual_change

    assert perpetual_change(line) is None


def test_a_cut_residue_is_read_from_its_description():
    """Phase cut Arming Gala's clause at its zone list's comma; the clause is the
    description's sentence with its trigger peeled."""
    from mtg_utils._card_ir.clause_grammar import residue_clause

    assert residue_clause(
        "library, and graveyard perpetually get +1/+1",
        (
            "At the beginning of your end step, creatures you control and creature "
            "cards in your hand, library, and graveyard perpetually get +1/+1."
        ),
    ) == (
        "creatures you control and creature cards in your hand, library, and "
        "graveyard perpetually get +1/+1"
    )


@pytest.mark.parametrize(
    ("clause", "zone"),
    [
        (
            (
                "conjure X duplicates of it into exile, where X is the number of "
                "oil counters on it"
            ),
            "Exile",
        ),
        (
            (
                "Conjure a duplicate of another target creature card in your "
                "graveyard onto the top of your library"
            ),
            "Library",
        ),
        ("shuffle those duplicates into your library", "Library"),
        # a shuffle of a library names no card
        ("shuffle your library", None),
        ("draw a card", None),
    ],
)
def test_parked_move_zone_grammar(clause, zone):
    from mtg_utils._card_ir.clause_grammar import parked_move_zone

    assert parked_move_zone(clause) == zone


def test_verb_list_pump_grammar_needs_the_description_to_hold_the_list():
    from mtg_utils._card_ir.clause_grammar import verb_list_pump

    residue = 'become black, gets +1/-1, and gains "{B}: Regenerate ~."'
    read = verb_list_pump(
        residue,
        'Until end of turn, target creature becomes black, gets +1/-1, and gains "{B}: Regenerate ~."',
    )
    assert read is not None
    assert (read.subject.recipient, read.power, read.toughness) == (
        "target",
        "+1",
        "-1",
    )
    assert (
        verb_list_pump(residue, "Target creature gets +1/-1 until end of turn.") is None
    )


@pytest.mark.retirement_canary
def test_moved_away_it_canary():
    """First Responder's "return another creature you control to its owner's
    hand, then put a number of +1/+1 counters equal to that creature's power on
    this creature": phase writes the counter on ``ParentTarget``, the bounced
    creature; a counter on a card in a hand grows nothing."""
    (rec,) = test_phase_records("First Responder")
    (trig,) = rec["triggers"]
    counter = trig["execute"]["sub_ability"]["effect"]
    assert counter["target"] == {"type": "ParentTarget"}, (
        "misparsed_shapes moved-away it: RETIRE-READY — phase binds First "
        "Responder's counter to the card. Delete _moved_away_its and this canary."
    )
    (fixed,) = correct_misparsed_shapes(rec)["triggers"]
    assert fixed["execute"]["sub_ability"]["effect"]["target"] == {"type": "SelfRef"}


@pytest.mark.retirement_canary
def test_flattened_boon_canary():
    """Flaming Fist Duskguard's "you get a boon with \\"When you cast your next
    creature spell, it perpetually gets +1/+0.\\"": phase writes a ``Pump`` on
    the controller; rewritten to phase's own ``CreateBoon``."""
    (rec,) = test_phase_records("Flaming Fist Duskguard")
    (trig,) = rec["triggers"]
    effect = trig["execute"]["effect"]
    assert (effect["type"], effect["target"]) == ("Pump", {"type": "Controller"}), (
        "misparsed_shapes flattened boon: RETIRE-READY — phase types Flaming Fist "
        "Duskguard's boon. Delete _flattened_boons and this canary."
    )
    (fixed,) = correct_misparsed_shapes(rec)["triggers"]
    boon = fixed["execute"]["effect"]
    assert boon["type"] == "CreateBoon"
    change = boon["trigger"]["execute"]["effect"]
    assert change["type"] == "ApplyPerpetual"
    assert change["modification"]["power"] == {"type": "Fixed", "value": 1}


def test_flattened_boon_leaves_a_player_pump_alone():
    """Dark Salvation's player-targeted ``Pump`` carries no boon text: it stays
    a ``Pump`` (its target the creature its sentence names: the player-target
    row, ``test_player_target_pump_canary``)."""
    (rec,) = test_phase_records("Dark Salvation")
    assert correct_misparsed_shapes(rec)["abilities"][0]["effect"]["type"] == "Pump"


# ── Phase v0.133.0's block: a bite's target, three Alchemy "it"s, a draw trigger ──


def _chain_effects(body: dict) -> list[dict]:
    out = []
    while isinstance(body, dict):
        out.append(body["effect"])
        body = body.get("sub_ability")
    return out


def _bite_body(rec: dict) -> dict:
    head = (
        rec["abilities"][0] if rec.get("abilities") else rec["triggers"][0]["execute"]
    )
    return next(e for e in _chain_effects(head) if e["type"] == "DealDamage")


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "target"),
    [
        (
            "Spirit Flare",
            {
                "type": "Or",
                "filters": [
                    {
                        "type": "Typed",
                        "type_filters": ["Creature"],
                        "controller": "Opponent",
                        "properties": [{"type": state}],
                    }
                    for state in ("Attacking", "Blocking")
                ],
            },
        ),
        (
            "Crush Underfoot",
            {
                "type": "Typed",
                "type_filters": ["Creature"],
                "controller": None,
                "properties": [],
            },
        ),
        (
            "Thorin, Mountain-king",
            {
                "type": "Typed",
                "type_filters": ["Creature"],
                "controller": None,
                "properties": [],
            },
        ),
    ],
)
def test_bite_target_canary(name, target):
    """ "It deals damage equal to its power to target attacking or blocking
    creature an opponent controls" (Spirit Flare): phase writes the damage on
    ``ParentTarget`` — the creature of yours that deals it — so the card reads
    as no bite. The stage writes the target the description names."""
    (rec,) = test_phase_records(name)
    assert _bite_body(rec)["target"] == {"type": "ParentTarget"}, (
        f"misparsed_shapes bite target: RETIRE-READY — phase types {name}'s "
        "recipient. Delete the bite row (and its grammar reader, "
        "clause_grammar.power_damage_target) once all three are typed, and this "
        "canary."
    )
    fixed = _bite_body(correct_misparsed_shapes(rec))
    assert fixed["target"] == target
    # the dealer is the earlier effect's creature, as phase writes its own
    # bites (Sylvan Smite), never the spell or the card itself
    assert fixed["damage_source"] == "Target"
    assert ("damage_equal_power", "bite") in {
        (s.key, s.subject) for s in test_signals(name)
    }


def test_the_bites_dealer_is_the_creature():
    """Phase's own bite of the same ``Anaphoric`` chain (Sylvan Smite) carries
    ``damage_source: Target``: the creature the earlier effect named deals the
    damage, so its deathtouch applies (CR 702.2b)."""
    from mtg_utils._card_ir.crosswalk import tag_of
    from mtg_utils._card_ir.trees import trees_for

    for name in ("Sylvan Smite", "Spirit Flare", "Crush Underfoot"):
        dealers = {
            getattr(c.node, "damage_source", None)
            for t in trees_for(test_card(name))
            for u in t.units
            for c in u.effects
            if tag_of(c.node) == "DealDamage"
        }
        assert dealers == {"Target"}, name


@pytest.mark.retirement_canary
@pytest.mark.parametrize("name", ["Crush Underfoot", "Gideon's Sacrifice"])
def test_untargeted_choice_canary(name):
    """ "Choose a Giant creature you control" (Crush Underfoot; its ruling: "You
    choose that Giant as Crush Underfoot resolves"): phase types a heading
    ``TargetOnly`` with no resolution timing, as if it targeted. The word
    "target" names no such object (CR 115.10a); the stage marks the choice as
    made on resolution, phase's mark on Daily Regimen."""
    (rec,) = test_phase_records(name)
    (head,) = rec["abilities"][:1]
    assert head["effect"]["type"] == "TargetOnly"
    assert not head.get("target_choice_timing"), (
        f"misparsed_shapes untargeted choice: RETIRE-READY — phase marks {name}'s "
        "choice. Delete the row and this canary."
    )
    fixed = correct_misparsed_shapes(rec)["abilities"][0]
    assert fixed["target_choice_timing"] == "Resolution"


def test_a_chosen_giant_is_no_target_of_yours():
    """Crush Underfoot names no creature of yours as a target, so it is no
    own-target spell (``has_own_target_spell``); Sylvan Smite's "target
    creature you control" is."""
    assert "own_target_spell" not in _keys("Crush Underfoot")
    assert "own_target_spell" in _keys("Sylvan Smite")


@pytest.mark.parametrize(
    "name",
    [
        "Delirium",  # "That creature deals damage equal to its power to the player"
        "Garruk Relentless",  # "… to him"
        "Alpha Brawl",  # "… to that creature"
    ],
)
def test_a_power_damage_to_no_target_creature_is_left(name):
    records = test_phase_records(name)
    assert all(correct_misparsed_shapes(rec) is rec for rec in records)


@pytest.mark.parametrize(
    ("text", "read"),
    [
        (
            "it deals damage equal to its power to target creature you don't control.",
            (None, "Opponent", False),
        ),
        (
            (
                "that creature deals damage equal to its power to up to one "
                "target creature."
            ),
            (None, None, True),
        ),
        ("That creature deals damage equal to its power to the player.", None),
        ("~ deals damage equal to its power to any target.", None),
    ],
)
def test_power_damage_target_grammar(text, read):
    from mtg_utils._card_ir.clause_grammar import power_damage_target

    got = power_damage_target(text)
    if read is None:
        assert got is None
    else:
        assert (got.subtype, got.controller, got.up_to) == read


@pytest.mark.retirement_canary
def test_parked_choice_canary():
    """Penregon Besieged's "choose a creature with the least toughness among
    creatures your opponents control. It perpetually gets -1/-1": phase parks
    the choice, so the change lands on nothing. The stage types it as phase's
    "Choose a Giant creature you control" (``TargetOnly``)."""
    (rec,) = test_phase_records("Penregon Besieged")
    choice = rec["triggers"][0]["execute"]["effect"]
    assert choice["type"] == "Unimplemented", (
        "misparsed_shapes parked choice: RETIRE-READY — phase types Penregon "
        "Besieged's choice. Delete the row and this canary."
    )
    body = correct_misparsed_shapes(rec)["triggers"][0]["execute"]
    fixed = body["effect"]
    assert fixed["type"] == "TargetOnly"
    # "choose" names no target (CR 115.10a): chosen as it resolves
    assert body["target_choice_timing"] == "Resolution"
    assert fixed["target"]["controller"] == "Opponent"
    (least,) = fixed["target"]["properties"]
    assert least["stat"] == "Toughness"
    assert least["value"]["qty"]["function"] == "Min"


@pytest.mark.retirement_canary
def test_beheld_it_canary():
    """Territorial Strike's "If a Dragon creature was beheld, it perpetually gets
    +2/+2": phase writes the change on ``ParentTarget``, the destroyed permanent.
    The "it" is the beheld Dragon (CR 701.4a, 701.4b), phase's
    ``CostPaidObject``."""
    (rec,) = test_phase_records("Territorial Strike")
    change = rec["abilities"][0]["sub_ability"]["effect"]
    assert change["target"] == {"type": "ParentTarget"}, (
        "misparsed_shapes beheld it: RETIRE-READY — phase binds Territorial "
        "Strike's 'it'. Delete the row and this canary (keep crosswalk.beholds "
        "if phase writes CostPaidObject)."
    )
    fixed = correct_misparsed_shapes(rec)["abilities"][0]["sub_ability"]["effect"]
    assert fixed["target"] == {"type": "CostPaidObject"}


@pytest.mark.retirement_canary
def test_hand_or_battlefield_choice_canary():
    """Scour the Scene's "choose a creature card in your hand or a creature you
    control": phase types a choice from the hand alone, with the creature you
    control an arm of its filter. The stage adds the battlefield as phase's
    ``additional_zones``."""
    (rec,) = test_phase_records("Scour the Scene")
    choose = next(t for t in rec["triggers"] if t["mode"] == "Sacrificed")["execute"][
        "effect"
    ]
    assert not choose.get("additional_zones"), (
        "misparsed_shapes hand-or-battlefield choice: RETIRE-READY — phase types "
        "Scour the Scene's second zone. Delete the row and this canary."
    )
    fixed = next(
        t
        for t in correct_misparsed_shapes(rec)["triggers"]
        if t["mode"] == "Sacrificed"
    )["execute"]["effect"]
    assert fixed["additional_zones"] == ["Battlefield"]


@pytest.mark.retirement_canary
def test_parked_draw_trigger_canary():
    """Darigaaz's Whelp's "Whenever you draw a Dragon card": phase leaves the
    mode ``Unknown``. The stage writes phase's ``Drawn`` on you, with the
    drawn card's subtype on ``valid_card``."""
    records = test_phase_records("Darigaaz's Whelp")
    rec = next(r for r in records if r.get("triggers"))
    parked = [t for t in rec["triggers"] if isinstance(t["mode"], dict)]
    assert parked, (
        "misparsed_shapes parked draw trigger: RETIRE-READY — phase types "
        "Darigaaz's Whelp's draw trigger. Delete the row and this canary."
    )
    fixed = [
        t for t in correct_misparsed_shapes(rec)["triggers"] if t["mode"] == "Drawn"
    ]
    assert [t["valid_card"]["type_filters"] for t in fixed] == [[{"Subtype": "Dragon"}]]
    assert ("draw_matters", "you") in {
        (s.key, s.scope) for s in test_signals("Darigaaz's Whelp")
    }


# ── The own-target block (2026-11-26): a choice anywhere in a target-free ability ─


def _target_only_bodies(rec: dict) -> list[dict]:
    heads = [
        *(rec.get("abilities") or ()),
        *(t["execute"] for t in rec.get("triggers") or ()),
    ]
    out = []
    for head in heads:
        body = head
        while isinstance(body, dict):
            if (body.get("effect") or {}).get("type") == "TargetOnly":
                out.append(body)
            body = body.get("sub_ability")
    return out


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    "name",
    [
        "Clarion Ultimatum",  # "Choose five permanents you control"
        "Temporal Firestorm",  # "Choose up to X creatures and/or planeswalkers …"
        "Ripples of Potential",  # "Proliferate, then choose any number of …"
        "Camouflage",  # "each defending player chooses any number of creatures"
    ],
)
def test_untargeted_choice_anywhere_canary(name):
    """An ability that states a choice and never says "target" targets nothing
    (CR 115.10a); phase types its selection as a ``TargetOnly`` with no
    resolution timing. The stage marks every such body as chosen on
    resolution."""
    (rec,) = test_phase_records(name)
    bodies = _target_only_bodies(rec)
    assert bodies
    assert not any(b.get("target_choice_timing") for b in bodies), (
        f"misparsed_shapes untargeted choice: RETIRE-READY — phase marks {name}'s "
        "choice. Delete its case; once none is left, the row."
    )
    fixed = _target_only_bodies(correct_misparsed_shapes(rec))
    assert all(b["target_choice_timing"] == "Resolution" for b in fixed)


@pytest.mark.parametrize(
    ("text", "chooses"),
    [
        ("Choose five permanents you control. For each of those permanents …", True),
        ("Proliferate, then choose any number of permanents you control.", True),
        ("Choose one — • Destroy target creature. • Draw a card.", False),
        # modal headings in every form (CR 700.2)
        ("Choose one or more — • Put a +1/+1 counter on each creature.", False),
        ("Choose one or both — • You gain 3 life. • Draw a card.", False),
        ("Choose one. • You gain 3 life. • Draw a card.", False),
        ("Choose three. • You gain 3 life.", False),
        ("Choose up to X creatures you control.", True),
        ("Choose two target creatures controlled by the same player.", False),
        (
            "Target opponent chooses a creature they control. Destroy that creature.",
            False,
        ),
        ('Equipped creature has "Choose a creature you control."', False),
    ],
)
def test_chooses_without_target_grammar(text, chooses):
    from mtg_utils._card_ir.clause_grammar import chooses_without_target

    assert chooses_without_target(text) is chooses


@pytest.mark.parametrize(
    ("name", "keys"),
    [
        ("Clarion Ultimatum", {"own_target_spell"}),
        ("Ripples of Potential", {"own_target_spell"}),
        ("Temporal Firestorm", {"per_target_payoff"}),
    ],
)
def test_a_choice_is_no_target_of_yours(name, keys):
    assert not keys & _keys(name)


# ── The own-target rows (2026-11-26): an untargeted object, a per-opponent head ──


def _bodies_of(rec: dict, tag: str) -> list[dict]:
    out = []

    def walk(o):
        if isinstance(o, dict):
            if (o.get("effect") or {}).get("type") == tag and "kind" in o:
                out.append(o)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk({k: rec.get(k) for k in ("abilities", "triggers")})
    return out


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "face", "tag"),
    [
        # "Create a token that's a copy of a permanent you control"
        (
            "Invasion of Alara // Awaken the Maelstrom",
            "Awaken the Maelstrom",
            "CopyTokenOf",
        ),
        # "Incubate 2, then transform an Incubator token you control"
        ("Sunder the Gateway", "Sunder the Gateway", "Transform"),
        # "You may turn a creature you control face up"
        ("Hustle // Bustle", "Bustle", "TurnFaceUp"),
        # "That player … may choose a creature they control"
        ("Flaming Gambit", "Flaming Gambit", "TargetOnly"),
        ("Calix, Guided by Fate", "Calix, Guided by Fate", "CopyTokenOf"),
        ("Ugin's Mastery", "Ugin's Mastery", "TurnFaceUp"),
    ],
)
def test_untargeted_object_canary(name, face, tag):
    """One object the text names without "target" ("a permanent you control",
    Flaming Gambit's "a creature they control") is chosen as the effect resolves (CR
    115.10a), but phase types it as a target. The stage writes phase's own
    mark for such a choice (Followed Footsteps, Agitator Ant). The census at
    v0.133.0 is 12 faces, all such choices by their text (Awaken the
    Maelstrom, Bustle, Calix, Crashing Boars, Crush Underfoot, Flaming Gambit,
    Guard Dogs, Myra the Magnificent, Sunder the Gateway, The Bean, Ugin's
    Mastery, Wormfang Crab); a phrase whose object says "target" anywhere is
    left (Dathon, His Heart Open's "Choose a counter on target enchantment")."""
    rec = next(r for r in test_phase_records(name) if r["name"] == face)
    bodies = [
        b for b in _bodies_of(rec, tag) if b["effect"]["target"].get("type") == "Typed"
    ]
    assert bodies
    assert not any(b.get("target_choice_timing") for b in bodies), (
        f"misparsed_shapes untargeted object: RETIRE-READY — phase marks {face}'s "
        "choice. Delete its case; once none is left, the row."
    )
    fixed = [
        b
        for b in _bodies_of(correct_misparsed_shapes(rec), tag)
        if b["effect"]["target"].get("type") == "Typed"
    ]
    assert any(b.get("target_choice_timing") == "Resolution" for b in fixed)


@pytest.mark.parametrize(
    ("text", "tags"),
    [
        ("Create a token that's a copy of a permanent you control.", {"CopyTokenOf"}),
        ("Create a token that's a copy of target creature you control.", set()),
        ("{2}: Choose a counter on target enchantment you control.", set()),
        ("Turn target face-down creature you control face up.", set()),
        ("Earthbend 3.", set()),
    ],
)
def test_untargeted_object_grammar(text, tags):
    from mtg_utils._card_ir.clause_grammar import untargeted_object_effects

    assert untargeted_object_effects(text) == tags


@pytest.mark.retirement_canary
def test_parked_per_opponent_head_canary():
    """Windgrace's Judgment's "For any number of opponents, destroy target
    nonland permanent that player controls": phase parks the head and types the
    destroy ``controller: You``. The stage writes Juvenile Mist Dragon's form,
    one target per opponent on a ``TargetPlayer`` filter (the only such head at
    v0.133.0)."""
    (rec,) = test_phase_records("Windgrace's Judgment")
    head = rec["abilities"][0]
    assert head["effect"]["type"] == "Unimplemented", (
        "misparsed_shapes per-opponent head: RETIRE-READY — phase types "
        "Windgrace's Judgment's head. Delete the row and this canary."
    )
    fixed = correct_misparsed_shapes(rec)["abilities"][0]
    assert fixed["effect"]["type"] == "Destroy"
    assert fixed["effect"]["target"]["controller"] == "TargetPlayer"
    assert fixed["multi_target"]["max"]["qty"]["filter"] == {"type": "Opponent"}


@pytest.mark.retirement_canary
def test_each_opponents_object_written_as_yours_canary():
    """Disorienting Choice's "For each opponent, choose up to one target artifact
    or enchantment that player controls. For each permanent chosen this way, its
    controller may exile it.": phase repeats the choice for each opponent and writes
    its filters ``controller: You`` before a clause done by the chosen object's
    controller. The stage writes them ``controller: Opponent``."""
    (rec,) = test_phase_records("Disorienting Choice")
    arms = rec["abilities"][0]["effect"]["target"]["filters"]
    assert {arm["controller"] for arm in arms} == {"You"}, (
        "misparsed_shapes each-opponent choice: RETIRE-READY — phase writes "
        "Disorienting Choice's filter. Delete the row and this canary."
    )
    fixed = correct_misparsed_shapes(rec)["abilities"][0]["effect"]["target"]
    assert {arm["controller"] for arm in fixed["filters"]} == {"Opponent"}
    # Nihiloor's "for each opponent, tap up to one untapped creature you
    # control" is right, and no "its controller" follows it: left alone
    (nihiloor,) = test_phase_records("Nihiloor")
    assert correct_misparsed_shapes(nihiloor) == nihiloor


@pytest.mark.retirement_canary
def test_starting_player_tapped_canary():
    """Captivating Crossroads's "During your first three turns of the game, ~
    enters tapped if you were the starting player" and Desert Cenote's "If you
    were the starting player, ~ enters tapped": phase types a plain "~ enters
    tapped" with no condition. The stage writes phase's ``WasStartingPlayer``
    on, so no read takes them as lands that always enter tapped; a Guildgate's
    plain clause is left alone."""
    for name in ("Captivating Crossroads", "Desert Cenote"):
        rec = test_phase_records(name)[0]
        taps = [
            r
            for r in rec.get("replacements") or ()
            if (r["execute"] or {}).get("effect", {}).get("type") == "SetTapState"
        ]
        assert taps
        assert all(r["condition"] is None for r in taps), (
            "misparsed_shapes starting-player tap: RETIRE-READY — phase types "
            f"{name}'s condition. Delete the row and this canary."
        )
        fixed = [
            r
            for r in correct_misparsed_shapes(rec)["replacements"]
            if (r["execute"] or {}).get("effect", {}).get("type") == "SetTapState"
        ]
        assert [r["condition"] for r in fixed] == [
            {"type": "WasStartingPlayer", "controller": "You"}
        ]
    gate = test_phase_records("Azorius Guildgate")[0]
    assert correct_misparsed_shapes(gate) is gate


@pytest.mark.retirement_canary
def test_double_team_canary():
    """Amber-Plate Ainok's "Double team": phase builds an attack trigger that
    creates a tapped and attacking token copy of the card. Double team
    conjures a duplicate of the card into its controller's hand (DD10.1 of
    the digital supplement). The stage writes the ``Conjure`` phase types for
    "conjure a duplicate of this card into your hand" (Endless Corridor); a
    printed attack-trigger token copy (Giant Space Amoeba) is left alone."""
    (rec,) = test_phase_records("Amber-Plate Ainok")
    (attack,) = [t for t in rec["triggers"] if t["mode"] == "Attacks"]
    assert attack["execute"]["effect"]["type"] == "CopyTokenOf", (
        "misparsed_shapes double team: RETIRE-READY — phase types Amber-Plate "
        "Ainok's double team. Delete the row and this canary."
    )
    (fixed,) = [
        t for t in correct_misparsed_shapes(rec)["triggers"] if t["mode"] == "Attacks"
    ]
    effect = fixed["execute"]["effect"]
    assert effect["type"] == "Conjure"
    assert effect["destination"] == "Hand"
    printed = test_phase_records("Giant Space Amoeba")[0]
    assert correct_misparsed_shapes(printed) is printed


@pytest.mark.retirement_canary
def test_token_trigger_unless_canary():
    """Mage's Attendant's "When this creature enters, create a 1/1 blue Wizard
    creature token with "{1}, Sacrifice this token: Counter target noncreature
    spell unless its controller pays {1}."": phase drops the token's ability
    and writes its "unless" on the enters trigger, paid by the triggering
    spell's controller. The stage removes the trigger's ``unless_pay``; a
    trigger that counters the spell it watches (Frost Titan's "counter that
    spell or ability unless its controller pays {2}") is left alone."""
    (rec,) = test_phase_records("Mage's Attendant")
    (trig,) = rec["triggers"]
    assert trig.get("unless_pay") is not None, (
        "misparsed_shapes token trigger unless: RETIRE-READY — phase no longer "
        "writes Mage's Attendant's token's own unless on its trigger. Delete the "
        "row and this canary."
    )
    (fixed,) = correct_misparsed_shapes(rec)["triggers"]
    assert "unless_pay" not in fixed
    assert fixed["execute"]["effect"]["type"] == "Token"
    titan = test_phase_records("Frost Titan")[0]
    assert correct_misparsed_shapes(titan) is titan


@pytest.mark.retirement_canary
@pytest.mark.parametrize("name", ["Sol'Kanar the Tainted", "Zuko, Conflicted"])
def test_self_exile_returned_to_an_opponent_canary(name):
    """Sol'Kanar the Tainted's and Zuko, Conflicted's "Exile ~, then return it
    (him) to the battlefield under an opponent's control.": phase types the mode's return as a plain ``ChangeZone`` to the
    battlefield with no ``enters_under``. The stage writes ``Opponent``, the
    value phase types for "enters under the control of an opponent of your
    choice" (Xantcha, Sleeper Agent's replacement); a mode returning the card
    under its owner's control (Ojutai Exemplars) is left alone."""
    (rec,) = test_phase_records(name)

    def back(face: dict) -> dict:
        (mode,) = [
            m
            for m in face["triggers"][0]["execute"]["mode_abilities"]
            if m["effect"]["type"] == "ChangeZone"
        ]
        return mode["sub_ability"]["effect"]

    assert "enters_under" not in back(rec), (
        "misparsed_shapes self-exile returned to an opponent: RETIRE-READY — "
        f"phase writes {name}'s return under an opponent's control. Delete "
        "the row and this canary."
    )
    fixed = back(correct_misparsed_shapes(rec))
    assert fixed["enters_under"] == "Opponent"
    assert fixed["destination"] == "Battlefield"
    assert "enters_under" not in back(rec)  # the input is untouched
    exemplars = correct_misparsed_shapes(test_phase_records("Ojutai Exemplars")[0])
    assert all(
        (m.get("sub_ability") or {}).get("effect", {}).get("enters_under") is None
        for t in exemplars["triggers"]
        for m in t["execute"].get("mode_abilities") or ()
    )


@pytest.mark.retirement_canary
def test_moved_reveal_canary():
    """Sibylline Soothsayer's "reveal cards … until you reveal a nonland card
    with mana value 3 or greater. Exile that card with three time counters on
    it": phase types the ``RevealUntil`` with ``kept_destination: Hand`` (its
    default) and then exiles the ``ParentTarget``. The stage writes the kept
    card's destination as the move's zone; a reveal-until with nothing after it
    (Hermit Druid) is left alone."""
    (rec,) = test_phase_records("Sibylline Soothsayer")
    (trig,) = [
        t for t in rec["triggers"] if t["execute"]["effect"]["type"] == "RevealUntil"
    ]
    assert trig["execute"]["effect"]["kept_destination"] == "Hand", (
        "misparsed_shapes moved reveal: RETIRE-READY — phase types Sibylline "
        "Soothsayer's kept card's destination. Delete the reveal-until row and "
        "this canary."
    )
    (fixed,) = [
        t
        for t in correct_misparsed_shapes(rec)["triggers"]
        if t["execute"]["effect"]["type"] == "RevealUntil"
    ]
    assert fixed["execute"]["effect"]["kept_destination"] == "Exile"
    tunnel = correct_misparsed_shapes(test_phase_records("Tunnel Vision")[0])
    reveals = [
        b["effect"]
        for a in tunnel["abilities"]
        for b in _chain_bodies(a)
        if b["effect"]["type"] == "RevealUntil"
    ]
    assert [r["kept_destination"] for r in reveals] == ["Library"]
    druid = test_phase_records("Hermit Druid")[0]
    assert correct_misparsed_shapes(druid) is druid


def _chain_bodies(body):
    while isinstance(body, dict):
        yield body
        body = body.get("sub_ability")


@pytest.mark.retirement_canary
def test_targeted_searcher_canary():
    """Scheming Symmetry's "Choose two target players. Each of them searches
    their library": phase types the players on a heading ``TargetOnly`` and the
    ``SearchLibrary`` with no ``target_player``. The stage writes the players'
    back-reference, ``DeclaredPlayer`` of the group the head declares."""
    (rec,) = test_phase_records("Scheming Symmetry")
    search = rec["abilities"][0]["sub_ability"]["effect"]
    assert search["type"] == "SearchLibrary"
    assert "target_player" not in search, (
        "misparsed_shapes targeted searcher: RETIRE-READY — phase names Scheming "
        "Symmetry's searchers. Delete the targeted-searcher row and this canary."
    )
    fixed = correct_misparsed_shapes(rec)["abilities"][0]["sub_ability"]["effect"]
    assert fixed["target_player"] == {"type": "DeclaredPlayer", "group": 0}


def test_a_search_by_target_players_keeps_its_top_stack_keys():
    """Scheming Symmetry's searchers, written by the stage, are players you
    target, you among them: the tutor read takes the search as able to be
    yours (``reads._players_you_chose``), so the card keeps its
    ``topdeck_stack|you|`` keys."""
    keys = {(s.key, s.scope, s.subject) for s in test_signals("Scheming Symmetry")}
    assert ("topdeck_stack", "you", "") in keys
    assert ("topdeck_stack", "you", "library") in keys


@pytest.mark.retirement_canary
def test_kicked_reissue_canary():
    """Reclaim the Wastes's "If this spell was kicked, search your library for
    two basic land cards instead of one": phase types the kicked search as a
    second ``SearchLibrary`` after the first's move and shuffle, under plain
    ``AdditionalCostPaid``. The stage moves it right after the first search as
    an ``AdditionalCostPaidInstead``, the first's move and shuffle its
    ``else_ability``, in Grow from the Ashes' form."""
    (rec,) = test_phase_records("Reclaim the Wastes")
    head = rec["abilities"][0]
    kicked = head["sub_ability"]["sub_ability"]["sub_ability"]
    assert kicked["condition"] == {"type": "AdditionalCostPaid"}, (
        "misparsed_shapes kicked re-issue: RETIRE-READY — phase types Reclaim the "
        "Wastes's kicked search as an instead. Delete the kicked-re-issue row of "
        "misparsed_shapes and this canary."
    )
    assert kicked["effect"]["type"] == "SearchLibrary"
    assert kicked["effect"]["count"] == {"type": "Fixed", "value": 2}
    fixed = correct_misparsed_shapes(rec)["abilities"][0]
    instead = fixed["sub_ability"]
    assert instead["condition"] == {"type": "AdditionalCostPaidInstead"}
    assert instead["effect"]["count"] == {"type": "Fixed", "value": 2}
    taken = [instead["effect"]["type"]]
    node = instead["sub_ability"]
    while node:
        taken.append(node["effect"]["type"])
        node = node["sub_ability"]
    assert taken == ["SearchLibrary", "ChangeZone", "Shuffle"]
    rest = instead["else_ability"]
    assert rest["effect"]["destination"] == "Hand"
    assert rest["sub_ability"]["effect"]["type"] == "Shuffle"
    assert rest["sub_ability"]["sub_ability"] is None
    # the input is untouched
    assert head["sub_ability"]["sub_ability"]["sub_ability"] is kicked


def test_an_instead_phase_types_is_left():
    """Grow from the Ashes's kicked search is phase's own "instead"
    (``AdditionalCostPaidInstead``), the form the row writes: no rewrite."""
    (rec,) = test_phase_records("Grow from the Ashes")
    assert correct_misparsed_shapes(rec) is rec


@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER], ids=lambda b: b.name)
def test_a_kicked_instead_of_one_is_weighed_not_added(board):
    """Reclaim the Wastes ({G}, kicker {3}): one land to the hand, or two when
    kicked "instead of one". The kicked arm at the one condition value and the
    unkicked at the rest (the owner's ruling R13): 0.95 x (2 x 0.70 + 1 x
    0.30) x 0.7807 = 1.2608 on limited (it read 1.7804, one land and two more
    added), as its sibling Aang's Journey reads."""
    links = draw_links(test_card("Reclaim the Wastes"))
    assert sorted((link.amount, link.branch[0].arm) for link in links) == [
        (1, "rest"),
        (2, "taken"),
    ]
    cond = inputs()["condition"]["value"]
    hand = (
        inputs()["delivered_share"]["value"]
        * (2 * cond + 1 * (1 - cond))
        * cast_by(1, board, "spell")
    )
    got = cards_gained(test_card("Reclaim the Wastes"), board)
    assert got == pytest.approx(hand, rel=0.005)


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "sentence", "prop"),
    [
        # "If the modified creature was sacrificed, draw a card."
        ("Lethal Throwdown", ("abilities", 0, "sub_ability"), {"type": "Modified"}),
        # "If the sacrificed creature was legendary, amass Orcs 2."
        (
            "Gríma Wormtongue",
            ("abilities", 0, "sub_ability"),
            {"type": "HasSupertype", "value": "Legendary"},
        ),
        # "If the sacrificed artifact was legendary, draw a card."
        (
            "Splitting the Powerstone",
            ("abilities", 0, "sub_ability"),
            {"type": "HasSupertype", "value": "Legendary"},
        ),
    ],
)
def test_sacrificed_guard_canary(name, sentence, prop):
    """A condition on the object a cost sacrificed, which phase leaves as an
    ``unparsed_condition`` parse warning and types nowhere: the sentence it
    gates is an unconditional new sentence. The stage writes Hellish
    Sideswipe's ``CostPaidObjectMatchesFilter`` on that sentence's body."""
    (rec,) = test_phase_records(name)

    def body(r: dict) -> dict:
        node: object = r
        for step in sentence:
            node = node[step]  # type: ignore[index]
        assert isinstance(node, dict)
        return node

    assert body(rec)["condition"] is None, (
        f"misparsed_shapes sacrificed guard: RETIRE-READY — phase types {name}'s "
        "condition on the sacrificed object. Delete the sacrificed-guard row of "
        "misparsed_shapes (and clause_grammar.sacrificed_guard / guard_sentence "
        "if nothing else reads them) and this canary."
    )
    assert body(rec)["sub_link"] == "SequentialSibling"
    condition = body(correct_misparsed_shapes(rec))["condition"]
    assert condition["type"] == "CostPaidObjectMatchesFilter"
    assert condition["filter"]["properties"] == [prop]
    assert body(rec)["condition"] is None  # the input is untouched


def test_the_modified_guard_serves_modified_matters_structurally():
    """Lethal Throwdown's "If the modified creature was sacrificed" written as
    a condition on the sacrificed object is a payoff of a modified creature of
    yours (CR 700.9): ``modified_matters|you|`` with no ledger row (the
    ``modified_reference_dropped`` bridge no longer reads it)."""
    from mtg_utils._analysis import lanes
    from mtg_utils._analysis.bridge_ledger import bridge_signals
    from mtg_utils._analysis.signals import extract_signals

    test_signals("Lethal Throwdown")  # seeds the snapshot's trees
    assert "modified_matters" in _keys("Lethal Throwdown")
    without = tuple(lane for lane in lanes._LANES if lane is not bridge_signals)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(lanes, "_LANES", without)
        keys = {
            (s.key, s.scope) for s in extract_signals(test_card("Lethal Throwdown"))
        }
    assert ("modified_matters", "you") in keys


def test_the_sacrificed_guard_reads_as_its_sibling_phase_types():
    """Lethal Throwdown's corrected draw is Hellish Sideswipe's ("If the
    sacrificed permanent was a Vehicle, draw a card"): both conditional,
    neither condition the walk sees a source of."""
    (fixed,) = draw_links(test_card("Lethal Throwdown"))
    (sibling,) = draw_links(test_card("Hellish Sideswipe"))
    assert fixed.conditional
    assert sibling.conditional
    assert fixed.own_condition == sibling.own_condition


@pytest.mark.parametrize(
    ("text", "read"),
    [
        ("the sacrificed creature was legendary", ("Creature", "Legendary")),
        ("the modified creature was sacrificed", ("Creature", "Modified")),
        ("the sacrificed artifact was legendary", ("Artifact", "Legendary")),
        ("that land was legendary", None),
        ("it has mana value less than the sacrificed permanent's mana value", None),
        ("the sacrificed creature was legendary and red", None),
    ],
)
def test_sacrificed_guard_grammar(text, read):
    got = sacrificed_guard(text)
    assert (None if got is None else (got.card_type, got.quality[1])) == read


@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER], ids=lambda b: b.name)
def test_a_draw_on_the_sacrificed_creatures_quality_reads_its_condition(board):
    """Lethal Throwdown ({B}): "If the modified creature was sacrificed, draw a
    card", the draw at the one condition value: 0.95 x 0.70 x 0.7807 = 0.5192
    on limited (it read 0.7417, no condition), as Hellish Sideswipe reads."""
    hand = (
        inputs()["delivered_share"]["value"]
        * inputs()["condition"]["value"]
        * cast_by(1, board, "spell")
    )
    assert cards_gained(test_card("Lethal Throwdown"), board) == pytest.approx(
        hand, rel=0.005
    )
    assert cards_gained(test_card("Hellish Sideswipe"), board) == pytest.approx(
        hand, rel=0.005
    )


@pytest.mark.retirement_canary
def test_opponent_option_token_canary():
    """Terrapact Intimidator's "target opponent may have you create two Lander
    tokens": phase types the ``Token`` as the controller's under the
    opponent's optional body, the form of Tempting Contract's "each opponent
    may create a Treasure token". The stage writes phase's
    ``OriginalController`` (its form for "target opponent may have you draw a
    card"), so the Landers read as yours; Tempting Contract's opponents'
    Treasure is left alone."""
    rec = test_phase_records("Terrapact Intimidator")[0]
    (trig,) = rec["triggers"]
    assert trig["execute"]["effect"]["owner"] == {"type": "Controller"}, (
        "misparsed_shapes opponent-option token: RETIRE-READY — phase types "
        "Terrapact Intimidator's creator. Delete the row and this canary."
    )
    (fixed,) = correct_misparsed_shapes(rec)["triggers"]
    assert fixed["execute"]["effect"]["owner"] == {"type": "OriginalController"}
    contract = test_phase_records("Tempting Contract")[0]
    assert correct_misparsed_shapes(contract) is contract


@pytest.mark.retirement_canary
def test_restated_bite_canary():
    """Chocobo Kick: "Target creature you control deals damage equal to its
    power to target creature an opponent controls. If this spell was kicked,
    the creature you control deals twice that much damage instead." Phase
    types the kicked damage on ``ParentTarget`` with no source, so the doubled
    damage reads as dealt by the spell to the creature of yours. The stage
    writes the replaced bite's target and source on it (CR 614.1a, 614.6):
    the creature of yours deals it to the opponent's creature, so no creature
    of yours dies to the card (0 on Commander; 0.607 before the row)."""
    (rec,) = test_phase_records("Chocobo Kick")
    bite = rec["abilities"][0]["sub_ability"]
    instead = bite["sub_ability"]["effect"]
    assert instead["target"] == {"type": "ParentTarget"}, (
        "misparsed_shapes restated bite: RETIRE-READY — phase types Chocobo "
        "Kick's kicked damage on the bite's target. Delete the restated-bite row "
        "and this canary."
    )
    assert not instead.get("damage_source")
    fixed = correct_misparsed_shapes(rec)["abilities"][0]["sub_ability"]
    assert fixed["sub_ability"]["effect"]["target"] == bite["effect"]["target"]
    assert fixed["sub_ability"]["effect"]["damage_source"] == "Target"
    from mtg_utils._analysis.links.impact import impact

    assert impact(test_card("Chocobo Kick"), COMMANDER, "yours")[0] == 0.0


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    "name", ["Korlash, Heir to Blackblade", "Page, Loose Leaf", "Skoa, Embermage"]
)
def test_name_split_discard_canary(name):
    """ "Grandeur — Discard another card named Korlash, Heir to Blackblade:
    …": phase cuts the name at its comma, a ``Discard`` of "korlash" and an
    ``Unimplemented`` cost leaf "Heir to Blackblade". The stage writes the name
    whole and drops the leaf (record fixes, part six, fix 7)."""
    (rec,) = test_phase_records(name)
    (cost,) = [
        body["cost"]
        for body in rec["abilities"]
        if (body.get("cost") or {}).get("type") == "Composite"
        and body["cost"]["costs"][0].get("type") == "Discard"
    ]
    rest = cost["costs"][1]
    assert rest["type"] == "Unimplemented", (
        f"misparsed_shapes name split: RETIRE-READY — phase keeps {name}'s name "
        "whole in its grandeur discard. Delete the name-split row and this canary."
    )
    fixed = correct_misparsed_shapes(rec)
    (fixed_cost,) = [
        body["cost"]
        for body in fixed["abilities"]
        if (body.get("cost") or {}).get("type") == "Composite"
        and body["cost"]["costs"][0].get("type") == "Discard"
    ]
    assert [leaf["type"] for leaf in fixed_cost["costs"]] == [
        leaf["type"] for leaf in cost["costs"] if leaf is not rest
    ]
    (named,) = [
        prop["name"]
        for prop in fixed_cost["costs"][0]["filter"]["properties"]
        if prop["type"] == "Named"
    ]
    assert named == name.lower()


@pytest.mark.retirement_canary
def test_mass_instead_as_one_object_canary():
    """Marsh Casualties: "Creatures target player controls get -1/-1 until end
    of turn. If this spell was kicked, those creatures get -2/-2 until end of
    turn instead." Phase types the kicked arm as a ``Pump`` on
    ``ParentTarget``, one object, after the ``PumpAll``. The stage writes the
    mass verb over the replaced instruction's creatures (CR 614.1a), so the
    numbers weigh the kicked sweep against the plain one (record fixes, part
    six, fix 6)."""
    (rec,) = test_phase_records("Marsh Casualties")
    body = rec["abilities"][0]
    instead = body["sub_ability"]["effect"]
    assert (instead["type"], instead["target"]) == (
        "Pump",
        {"type": "ParentTarget"},
    ), (
        "misparsed_shapes mass instead: RETIRE-READY — phase types Marsh "
        "Casualties' kicked -2/-2 as the mass verb. Delete the mass-instead row "
        "and this canary."
    )
    fixed = correct_misparsed_shapes(rec)["abilities"][0]["sub_ability"]["effect"]
    assert fixed["type"] == "PumpAll"
    assert fixed["target"] == body["effect"]["target"]
    assert (fixed["power"], fixed["toughness"]) == (
        instead["power"],
        instead["toughness"],
    )


@pytest.mark.retirement_canary
@pytest.mark.parametrize("name", ["Goblin Kaboomist", "Goblin Bangchuckers"])
def test_flip_self_damage_canary(name):
    """ "If you lose the flip, this creature deals 2 damage to itself" (Goblin
    Kaboomist's upkeep trigger, Goblin Bangchuckers' {T}): phase types the
    targeted form's damage (``ParentTarget``, ``damage_source: Target``) in
    an ability that targets nothing before its flip. The stage writes phase's
    own form of a card damaging itself (``SelfRef``, Psionic Entity)."""
    (rec,) = test_phase_records(name)
    bodies = [*(rec.get("abilities") or ()), *(t["execute"] for t in rec["triggers"])]
    flips = [
        body["effect"]
        for head in bodies
        for body in _chain_of(head)
        if body["effect"].get("type") == "FlipCoins"
    ]
    (lose,) = [flip["lose_effect"]["effect"] for flip in flips]
    assert (lose["target"], lose.get("damage_source")) == (
        {"type": "ParentTarget"},
        "Target",
    ), (
        f"misparsed_shapes flip self-damage: RETIRE-READY — phase types {name}'s "
        "damage to itself. Delete the flip self-damage row and this canary."
    )
    from mtg_utils._analysis.links.deaths import card_leave_links

    selves = [
        link for link in card_leave_links(test_card(name)) if link.whose == "self"
    ]
    assert [(link.route, link.amount) for link in selves] == [("damage", 2)]


def _chain_of(body: dict | None):
    while isinstance(body, dict):
        yield body
        body = body.get("sub_ability")


def test_a_flip_that_damages_the_card_counts_the_card_once():
    """Goblin Kaboomist (1/2): its Land Mine token's "2 damage to target
    attacking creature without flying" reads 0.377 of your creatures on
    Commander, as before the row; the lost flip's 2 damage now kills the card
    itself, counted once (``impact``: a card takes itself once), read 0.642,
    the card read whole a use with no chance of the use (a link of the card
    itself reads neither its conditions nor its flip's half), so 0.377 +
    0.642 = 1.018."""
    from mtg_utils._analysis.links.impact import impact

    got = impact(test_card("Goblin Kaboomist"), COMMANDER, "yours")[0]
    assert got == pytest.approx(0.856, abs=0.005)  # repinned: hold's level (slice H)


@pytest.mark.retirement_canary
def test_flip_two_targets_canary():
    """Mogg Assassin: "{T}: You choose target creature an opponent controls,
    and that opponent chooses target creature. Flip a coin. If you win the
    flip, destroy the creature you chose. If you lose the flip, destroy the
    creature your opponent chose." Phase types both outcomes as one
    ``Destroy`` on ``ParentTarget``; the stage writes the win on the first
    declared target and the loss on the second (``ParentTargetSlot``)."""
    (rec,) = test_phase_records("Mogg Assassin")
    flip = rec["abilities"][0]["sub_ability"]["sub_ability"]["effect"]
    assert flip["win_effect"]["effect"] == flip["lose_effect"]["effect"], (
        "misparsed_shapes flip two targets: RETIRE-READY — phase types Mogg "
        "Assassin's outcomes on their own targets. Delete the flip-targets row "
        "and this canary."
    )
    from mtg_utils._analysis.links.deaths import card_leave_links

    links = [
        link for link in card_leave_links(test_card("Mogg Assassin")) if link.creature
    ]
    assert sorted((link.whose, [b.arm for b in link.branch]) for link in links) == [
        ("either", ["lose_effect"]),
        ("theirs", ["win_effect"]),
    ]


def test_a_lost_flip_destroys_the_creature_the_opponent_chose():
    """Mogg Assassin's lost flip destroys any creature the opponent chose,
    yours among them: 0.371 of your creatures on Commander, the same destroy
    as the win's read on your side, at the flip's half (either/or outcomes'
    S7: 0.742 repeating, a half; none before the row). Theirs, the win's
    destroy at its half, the two arms not added (held: the record holds no
    chooser for the loss's target): 0.3625."""
    from mtg_utils._analysis.links.impact import impact

    card = test_card("Mogg Assassin")
    assert impact(card, COMMANDER, "yours")[0] == pytest.approx(
        0.282, abs=0.005
    )  # repinned: hold's level (slice H)
    assert impact(card, COMMANDER, "theirs")[0] == pytest.approx(
        0.2756, abs=0.005
    )  # repinned: hold's level (slice H)


@pytest.mark.retirement_canary
@pytest.mark.parametrize("name", ["Burn the Impure", "Compleat Devotion"])
def test_keyword_if_canary(name):
    """Burn the Impure ("If that creature has infect, Burn the Impure deals 3
    damage to that creature's controller") and Compleat Devotion ("If that
    creature has toxic, draw a card") add an instruction; phase gates it on
    ``TargetHasKeywordInstead``, whose override swaps the instruction it hangs
    on. The stage writes a ``TargetMatchesFilter`` over the keyword, so the
    damage to the creature and the pump keep no exclusive outcome."""
    (rec,) = test_phase_records(name)
    sub = rec["abilities"][0]["sub_ability"]
    assert sub["condition"]["type"] == "TargetHasKeywordInstead", (
        f"misparsed_shapes keyword if: RETIRE-READY — phase types {name}'s "
        "added instruction without an override. Delete the keyword-if row and "
        "this canary."
    )
    fixed = correct_misparsed_shapes(rec)["abilities"][0]["sub_ability"]
    assert fixed["condition"]["type"] == "TargetMatchesFilter"
    assert fixed["condition"]["filter"]["properties"] == [
        {"type": "WithKeyword", "value": sub["condition"]["keyword"]}
    ]


def test_a_keyword_if_leaves_the_first_instruction_out_of_any_outcome():
    """Burn the Impure's 3 damage to its target creature happens whatever the
    creature is: its link sits in no exclusive outcome. Hexgold Slash's "If
    that creature has toxic, Hexgold Slash deals 4 damage to that creature
    instead" is a true "instead" and keeps its two arms."""
    from mtg_utils._analysis.links.deaths import card_leave_links

    burn = [
        link for link in card_leave_links(test_card("Burn the Impure")) if link.creature
    ]
    assert [(link.amount, link.branch) for link in burn] == [(3, ())]
    slash = [
        link for link in card_leave_links(test_card("Hexgold Slash")) if link.creature
    ]
    assert sorted(b.arm for link in slash for b in link.branch) == ["rest", "taken"]


@pytest.mark.retirement_canary
def test_parked_escape_trigger_canary():
    """Pharika's Spawn: "This creature escapes with two +1/+1 counters on it.
    When it enters this way, each opponent sacrifices a non-Gorgon creature of
    their choice." Phase parks the paragraph whole as a ``Spell`` ability's
    ``enters_with_clause``, so its edict reads as the cast's own effect. The
    stage writes the replacement phase types on the other escape faces (Woe
    Strider's ``Moved`` under ``CastViaEscape``) and the linked trigger under
    the condition phase writes on a trigger that asks whether the card
    escaped (Kroxa's ``CastVariantPaid`` ``Escape``), its instruction the
    parked clause; a typed escape face is left alone."""
    (rec,) = test_phase_records("Pharika's Spawn")
    (parked,) = rec["abilities"]
    assert parked["effect"]["type"] == "Unimplemented", (
        "misparsed_shapes parked escape trigger: RETIRE-READY — phase types "
        "Pharika's Spawn's escape and its linked trigger. Delete the row and "
        "this canary."
    )
    assert parked["effect"]["name"] == "enters_with_clause"
    assert not rec.get("replacements")
    fixed = correct_misparsed_shapes(rec)
    assert not fixed.get("abilities")
    (repl,) = fixed["replacements"]
    assert repl["condition"] == {"type": "CastViaEscape"}
    assert repl["execute"]["effect"]["count"] == {"type": "Fixed", "value": 2}
    assert repl["execute"]["effect"]["counter_type"] == "P1P1"
    (trig,) = fixed["triggers"]
    assert trig["condition"] == {"type": "CastVariantPaid", "variant": "Escape"}
    assert trig["valid_card"] == {"type": "SelfRef"}
    assert trig["destination"] == "Battlefield"
    assert trig["execute"]["effect"]["description"] == (
        "each opponent sacrifices a non-Gorgon creature of their choice."
    )
    sibling = test_phase_records("Woe Strider")[0]
    assert correct_misparsed_shapes(sibling) is sibling


def test_escape_trigger_grammar():
    """The clause grammar reads an escape's counters and its linked trigger,
    and nothing else."""
    from mtg_utils._card_ir.clause_grammar import escape_trigger

    read = escape_trigger(
        "~ escapes with two +1/+1 counters on it. When it enters this way, "
        "each opponent sacrifices a non-Gorgon creature of their choice."
    )
    assert read is not None
    assert read.counters == 2
    assert read.escapes_with == "~ escapes with two +1/+1 counters on it."
    assert read.instruction == (
        "each opponent sacrifices a non-Gorgon creature of their choice."
    )
    assert escape_trigger("~ escapes with two +1/+1 counters on it.") is None
    assert (
        escape_trigger(
            "~ enters with two +1/+1 counters on it. When it enters this way, draw a card."
        )
        is None
    )


@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER])
def test_an_escape_only_trigger_is_never_on_the_counted_cast(board):
    """Pharika's Spawn's edict triggers only when it entered by escape (CR
    702.138c), and escape casts it from a graveyard (CR 702.138a), never the
    cast from the hand the numbers count (the owner's ruling G71: "Never, like
    mayhem"). By hand: 0 of the opponents' creatures on every board (main read
    the edict as the cast's own effect: 0.789 / 0.843 / 1.923 on limited /
    Brawl / Commander), and the card leaves the removal and wipe rows it sat
    in on all three."""
    from mtg_utils._analysis.links.impact import impact
    from mtg_utils._analysis.links.labels import removes_for_a_row, sweeps_for_a_row

    card = test_card("Pharika's Spawn")
    assert impact(card, board, "theirs")[0] == pytest.approx(0.0, abs=0.005)
    assert not removes_for_a_row(card, board)
    assert not sweeps_for_a_row(card, board)


def test_an_escape_only_trigger_is_no_recast_payload():
    """G79: Pharika's Spawn's edict goes off only "When it enters this way",
    after an escape (CR 702.138c), a cast from a graveyard; a bounce and a
    recast from the hand never set it off, so ``recast_etb`` skips the
    trigger (``reads.cast_held`` False). A cast condition a recast from the
    hand can pay again keeps the lane: spectacle (CR 702.137a: "You may pay
    [cost] rather than pay this spell's mana cost if an opponent lost life
    this turn": Rafter Demon) and sneak (CR 702.190a: Leonardo, Leader in
    Blue's "if his sneak cost was paid")."""
    assert "recast_etb" not in _keys("Pharika's Spawn")
    assert "edict_makers" in _keys("Pharika's Spawn")
    assert "recast_etb" in _keys("Rafter Demon")
    assert "recast_etb" in _keys("Leonardo, Leader in Blue")


@pytest.mark.retirement_canary
def test_self_exile_transformed_canary():
    """Chandra, Fire of Kaladesh's "{T}: Chandra deals 1 damage to target
    player or planeswalker. If Chandra has dealt 3 or more damage this turn,
    exile her, then return her to the battlefield transformed under her
    owner's control.": phase types the exile on ``ParentTarget`` (the damage's
    target) with no condition and no return (parse warning
    ``SwallowedClause``). The stage writes Jace, Vryn's Prodigy's form: the
    exile of ``SelfRef``, then its return to the battlefield transformed,
    each under "~ has dealt 3 or more damage this turn"."""
    front, _back = test_phase_records(
        "Chandra, Fire of Kaladesh // Chandra, Roaring Flame"
    )
    (ability,) = front["abilities"]
    exile = ability["sub_ability"]
    assert exile["effect"]["target"] == {"type": "ParentTarget"}, (
        "misparsed_shapes self-exile returned transformed: RETIRE-READY — "
        "phase types Chandra, Fire of Kaladesh's exile on the card itself. "
        "Delete the row and this canary."
    )
    assert exile["sub_ability"] is None
    assert exile["condition"] is None
    (fixed,) = correct_misparsed_shapes(front)["abilities"]
    exile = fixed["sub_ability"]
    assert exile["effect"]["target"] == {"type": "SelfRef"}
    back = exile["sub_ability"]["effect"]
    assert back["destination"] == "Battlefield"
    assert back["enter_transformed"] is True
    assert back["target"] == {"type": "ParentTarget"}
    for body in (exile, exile["sub_ability"]):
        condition = body["condition"]
        assert condition["lhs"]["qty"]["type"] == "DamageDealtThisTurn"
        assert condition["lhs"]["qty"]["source"] == {"type": "SelfRef"}
        assert (condition["comparator"], condition["rhs"]["value"]) == ("GE", 3)
    assert front["abilities"][0]["sub_ability"]["sub_ability"] is None  # untouched
    # an exile of what the earlier body named is left alone: "When this
    # creature enters, target opponent reveals their hand and you choose a
    # nonland card from it. Exile that card." (Tidehollow Sculler)
    (sculler,) = test_phase_records("Tidehollow Sculler")
    assert correct_misparsed_shapes(sculler) is sculler


@pytest.mark.retirement_canary
def test_parked_copies_exiled_canary():
    """Hate Mirage's "For each of those creatures, create a token that's a copy
    of that creature. Those tokens gain haste. Exile them at the beginning of
    the next end step.": phase parks the copies (``unparsed_quantity``) and
    types the haste and the delayed exile on ``ParentTarget``, the chosen
    creatures. The stage writes Twinflame's copy (a ``CopyTokenOf`` of
    ``ParentTarget`` owned by the ``Controller``) and Saheeli, the Gifted's
    grant on ``LastCreated`` and delayed exile of the ``TrackedSet``; Twinflame,
    which phase types so, is left alone."""
    (rec,) = test_phase_records("Hate Mirage")
    (ability,) = rec["abilities"]
    copies = ability["sub_ability"]
    assert copies["effect"]["type"] == "Unimplemented", (
        "misparsed_shapes parked copies exiled: RETIRE-READY — phase types "
        "Hate Mirage's copies. Delete the row and this canary."
    )
    (fixed,) = correct_misparsed_shapes(rec)["abilities"]
    copies = fixed["sub_ability"]
    assert copies["effect"]["type"] == "CopyTokenOf"
    assert copies["effect"]["target"] == {"type": "ParentTarget"}
    assert copies["effect"]["owner"] == {"type": "Controller"}
    grant = copies["sub_ability"]["effect"]
    assert grant["type"] == "GenericEffect"
    assert grant["static_abilities"][0]["affected"] == {"type": "LastCreated"}
    delayed = copies["sub_ability"]["sub_ability"]["effect"]
    assert delayed["uses_tracked_set"] is True
    assert delayed["effect"]["effect"]["target"]["type"] == "TrackedSet"
    assert rec["abilities"][0]["sub_ability"]["effect"]["type"] == "Unimplemented"
    (twinflame,) = test_phase_records("Twinflame")
    assert correct_misparsed_shapes(twinflame) is twinflame


@pytest.mark.retirement_canary
def test_tokens_created_with_it_canary():
    """Tetravus's "you may exile any number of tokens created with this
    creature": phase drops "created with this creature" and types the exile
    on a typeless ``Token`` filter with no controller. Every token Tetravus
    makes is its controller's (CR 111.2), so the stage writes the filter's
    ``controller: You`` (Chitterspitter's form for a token of yours); Dual
    Nature ("its controller creates a token"), whose tokens can be another
    player's, is left alone."""
    (rec,) = test_phase_records("Tetravus")

    def exiled(face: dict) -> dict:
        (exile,) = [
            t["execute"]["effect"]
            for t in face["triggers"]
            if t["execute"]["effect"]["type"] == "ChangeZone"
        ]
        return exile["target"]

    assert exiled(rec)["controller"] is None, (
        "misparsed_shapes tokens created with it: RETIRE-READY — phase types "
        "Tetravus's tokens. Delete the row and this canary."
    )
    fixed = exiled(correct_misparsed_shapes(rec))
    assert fixed["controller"] == "You"
    assert [p["type"] for p in fixed["properties"]] == ["Token"]
    assert exiled(rec)["controller"] is None  # the input is untouched
    (dual,) = test_phase_records("Dual Nature")
    assert correct_misparsed_shapes(dual) is dual


@pytest.mark.retirement_canary
def test_dug_card_exile_canary():
    """Nahiri's Warcrafting's "deals 5 damage to target creature, planeswalker,
    or battle. Look at the top X cards of your library … You may exile one of
    those cards.": phase types the exile on ``ParentTarget`` right after the
    ``Dig``, which every read binds to the damage's target. The stage writes
    Dimir Machinations's form, the exile of the ``TrackedSet`` the ``Dig`` set
    aside; Psychic Surgery, whose ``ParentTarget`` can name only the dug card
    (no earlier object), is left alone."""
    (rec,) = test_phase_records("Nahiri's Warcrafting")

    def exile(face: dict) -> dict:
        (ability,) = face["abilities"]
        return ability["sub_ability"]["sub_ability"]["effect"]

    assert exile(rec)["target"] == {"type": "ParentTarget"}, (
        "misparsed_shapes dug card exile: RETIRE-READY — phase types Nahiri's "
        "Warcrafting's exile on the dug card. Delete the row and this canary."
    )
    fixed = exile(correct_misparsed_shapes(rec))
    assert fixed["type"] == "ChangeZone"
    assert fixed["destination"] == "Exile"
    assert fixed["target"]["type"] == "TrackedSet"
    assert exile(rec)["target"] == {"type": "ParentTarget"}  # untouched
    (surgery,) = test_phase_records("Psychic Surgery")
    assert correct_misparsed_shapes(surgery) is surgery


@pytest.mark.retirement_canary
def test_aura_revealed_destroy_canary():
    """Paroxysm's "that player reveals the top card of their library. If that
    card is a land card, destroy that creature": phase types the destroy on
    ``ParentTarget`` after the ``RevealTop`` under a ``TargetMatchesFilter`` of
    ``Land``, so every read destroys the revealed land card. The stage writes
    Yoke of the Damned's "destroy enchanted creature" and Harsh Deceiver's
    check of the revealed card (``RevealedHasCardType``); Erosion's destroy of
    its trigger's own land and Coiling Oracle's move of its revealed card are
    left alone."""
    (rec,) = test_phase_records("Paroxysm")

    def destroy(face: dict) -> dict:
        return face["triggers"][0]["execute"]["sub_ability"]

    assert destroy(rec)["effect"]["target"] == {"type": "ParentTarget"}, (
        "misparsed_shapes Aura revealed destroy: RETIRE-READY — phase types "
        "Paroxysm's destroy on the enchanted creature. Delete "
        "_aura_revealed_removals and this canary."
    )
    fixed = destroy(correct_misparsed_shapes(rec))
    assert fixed["effect"]["type"] == "Destroy"
    assert fixed["effect"]["target"]["type_filters"] == ["Creature"]
    assert fixed["effect"]["target"]["properties"] == [{"type": "EnchantedBy"}]
    assert fixed["condition"] == {
        "type": "RevealedHasCardType",
        "card_types": ["Land"],
    }
    assert destroy(rec)["effect"]["target"] == {"type": "ParentTarget"}  # untouched
    for name in ("Erosion", "Coiling Oracle"):
        (other,) = test_phase_records(name)
        assert correct_misparsed_shapes(other) is other, name


@pytest.mark.retirement_canary
def test_milled_card_put_canary():
    """Lluwen, Imperfect Naturalist's "mill four cards, then you may put a
    creature or land card from among the milled cards on top of your library":
    phase types the put's ``Or`` of ``Creature`` and ``Land`` with no zone, so
    every read takes it as a tuck of a permanent. The stage writes the form
    phase types for Dredger's Insight's "an artifact, creature, or land card
    from among the milled cards": a ``TrackedSetFiltered`` of the mill's set
    holding the put's own filter. Glowspore Shaman, whose put names its
    graveyard, and Dredger's Insight, already in that form, are left alone."""
    (rec,) = test_phase_records("Lluwen, Imperfect Naturalist")

    def put(face: dict) -> dict:
        return face["triggers"][0]["execute"]["sub_ability"]["effect"]

    target = put(rec)["target"]
    zoneless = target.get("type") == "Or" and all(
        arm.get("controller") is None and not arm.get("properties")
        for arm in target.get("filters") or ()
    )
    assert zoneless, (
        "misparsed_shapes milled card put: RETIRE-READY — phase types the zone "
        "of Lluwen, Imperfect Naturalist's put. Delete _milled_card_puts and "
        "this canary."
    )
    fixed = put(correct_misparsed_shapes(rec))
    assert fixed["type"] == "PutAtLibraryPosition"
    assert fixed["target"] == {"type": "TrackedSetFiltered", "id": 0, "filter": target}
    assert put(rec)["target"]["type"] == "Or"  # the record itself untouched
    (insight,) = test_phase_records("Dredger's Insight")
    phase_form = insight["triggers"][1]["execute"]["sub_ability"]["effect"]["target"]
    assert phase_form.keys() == fixed["target"].keys()
    assert phase_form["type"] == "TrackedSetFiltered"
    assert correct_misparsed_shapes(insight) is insight
    (shaman,) = test_phase_records("Glowspore Shaman")
    assert correct_misparsed_shapes(shaman) is shaman


@pytest.mark.retirement_canary
def test_dropped_owned_target_canary():
    """Become Anonymous's "Exile target nontoken creature you own and the top
    two cards of your library …": phase types the exile's ``Typed``
    ``Creature`` with ``NonToken`` and no ``Owned``, any player's creature.
    The stage adds phase's ``Owned`` of ``You`` (Time Machine's "target
    nontoken creature you own") where the shared clause grammar reads the
    filter's types inside a "you own" object phrase; The Eagles Are Coming!'s
    mass return of the chosen creatures (its ``TargetOnly`` holds the owner)
    and Word of Undoing ("all white Auras you own attached to it") are left
    alone."""
    (rec,) = test_phase_records("Become Anonymous")

    def exiled(face: dict) -> dict:
        (ability,) = face["abilities"]
        return ability["effect"]["target"]

    assert exiled(rec)["properties"] == [{"type": "NonToken"}], (
        "misparsed_shapes dropped owned target: RETIRE-READY — phase types "
        "Become Anonymous's owner. Delete _dropped_owned_targets and this canary."
    )
    assert exiled(correct_misparsed_shapes(rec))["properties"] == [
        {"type": "NonToken"},
        {"type": "Owned", "controller": "You"},
    ]
    assert exiled(rec)["properties"] == [{"type": "NonToken"}]  # untouched
    for name in ("The Eagles Are Coming!", "Word of Undoing"):
        (other,) = test_phase_records(name)
        assert correct_misparsed_shapes(other) is other, name


@pytest.mark.parametrize(
    ("text", "phrases"),
    [
        (
            (
                "Exile target nontoken creature you own and the top two cards "
                "of your library in a face-down pile"
            ),
            ({"nontoken", "creature"},),
        ),
        (
            (
                "Return one or two target creatures and/or enchantments you "
                "own to your hand."
            ),
            ({"creatures", "and/or", "enchantments"},),
        ),
        (
            "Return target creature and all white Auras you own attached to it",
            ({"white", "auras"},),
        ),
        ("Destroy target creature you control.", ()),
        ('Enchanted creature has "Exile target creature you own."', ()),
    ],
)
def test_targets_you_own(text, phrases):
    assert targets_you_own(text) == tuple(frozenset(p) for p in phrases)


def _trigger_damage(face: dict, index: int = 0) -> dict:
    """The ``DealDamage`` effect in a face's trigger's chain."""
    body = face["triggers"][index]["execute"]
    while body["effect"]["type"] != "DealDamage":
        body = body["sub_ability"]
    return body["effect"]


@pytest.mark.retirement_canary
def test_spell_source_damage_canary():
    """Justice's "Whenever a red creature or spell deals damage, ~ deals that
    much damage to that creature's or spell's controller": phase types the
    damage on ``TriggeringSource``, the source, which can be a spell (no
    damage is dealt to a spell, CR 120.1). The stage writes Flameblade Angel's
    "that source's controller" (``ParentTargetController``); Guilty
    Conscience's and Tephraderm's damage to their creature are left alone."""
    (rec,) = test_phase_records("Justice")
    assert _trigger_damage(rec, 1)["target"] == {"type": "TriggeringSource"}, (
        "misparsed_shapes spell-source damage: RETIRE-READY — phase types "
        "Justice's controller. Delete _spell_sources_damaged and this canary."
    )
    fixed = _trigger_damage(correct_misparsed_shapes(rec), 1)
    assert fixed["target"] == {"type": "ParentTargetController"}
    assert _trigger_damage(rec, 1)["target"] == {"type": "TriggeringSource"}
    for name in ("Guilty Conscience", "Tephraderm"):
        (other,) = test_phase_records(name)
        assert correct_misparsed_shapes(other) is other, name


@pytest.mark.retirement_canary
def test_fallback_player_damage_canary():
    """Suffocation's "~ deals 4 damage to the controller of the last red
    instant or sorcery spell that dealt damage to you this turn": phase types
    ``Any`` with a ``TargetFallback`` warning naming that phrase. The stage
    writes the player (``ParentTargetController``); Lightning Bolt's any
    target is left alone."""
    (rec,) = test_phase_records("Suffocation")
    damage = next(
        a["effect"] for a in rec["abilities"] if a["effect"]["type"] == "DealDamage"
    )
    assert damage["target"] == {"type": "Any"}, (
        "misparsed_shapes fallback player damage: RETIRE-READY — phase types "
        "Suffocation's player. Delete _fallback_players_damaged and this canary."
    )
    fixed = next(
        a["effect"]
        for a in correct_misparsed_shapes(rec)["abilities"]
        if a["effect"]["type"] == "DealDamage"
    )
    assert fixed["target"] == {"type": "ParentTargetController"}
    (bolt,) = test_phase_records("Lightning Bolt")
    assert correct_misparsed_shapes(bolt) is bolt


@pytest.mark.retirement_canary
def test_attached_controller_damage_canary():
    """Mind Whip's "At the beginning of the upkeep of enchanted creature's
    controller, that player may pay {3}. If they don't, ~ deals 2 damage to
    that player and you tap that creature": phase types the damage on
    ``ParentTarget``, the enchanted creature. The stage writes Cursed Land's
    ``TriggeringPlayer`` and leaves the tap on the creature; Cursed Land is
    left alone."""
    (rec,) = test_phase_records("Mind Whip")
    assert _trigger_damage(rec)["target"] == {"type": "ParentTarget"}, (
        "misparsed_shapes attached controller damage: RETIRE-READY — phase "
        "types Mind Whip's player. Delete _attached_controllers_damaged and "
        "this canary."
    )
    fixed = correct_misparsed_shapes(rec)
    assert _trigger_damage(fixed)["target"] == {"type": "TriggeringPlayer"}
    tap = fixed["triggers"][0]["execute"]["sub_ability"]["sub_ability"]["effect"]
    assert tap["type"] == "SetTapState"
    assert tap["target"] == {"type": "ParentTarget"}
    (cursed,) = test_phase_records("Cursed Land")
    assert correct_misparsed_shapes(cursed) is cursed


@pytest.mark.retirement_canary
@pytest.mark.parametrize("name", ["Divine Reckoning", "Last One Standing"])
def test_rest_destroyed_canary(name):
    """Divine Reckoning's "Each player chooses a creature they control. Destroy
    the rest." and Last One Standing's "Choose a creature at random, then
    destroy the rest.": phase types a
    ``Destroy`` of the choice's ``TrackedSet``. The stage writes Duneblast's
    ``DestroyAll`` of the creatures not in the set; Highcliff Felidar's
    "Destroy those creatures" is left alone."""
    (rec,) = test_phase_records(name)
    destroy = rec["abilities"][0]["sub_ability"]["effect"]
    assert destroy == {
        "type": "Destroy",
        "target": {"type": "TrackedSet", "id": 0},
        "cant_regenerate": False,
    }, (
        "misparsed_shapes rest destroyed: RETIRE-READY — phase types the rest. "
        "Delete _rest_destroyed and this canary."
    )
    fixed = correct_misparsed_shapes(rec)["abilities"][0]["sub_ability"]["effect"]
    assert fixed["type"] == "DestroyAll"
    assert fixed["target"]["type_filters"] == ["Creature"]
    assert fixed["target"]["properties"] == [
        {"type": "Not", "prop": {"type": "InTrackedSet", "id": 0}}
    ]
    (felidar,) = test_phase_records("Highcliff Felidar")
    assert correct_misparsed_shapes(felidar) is felidar


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("Each player chooses a creature they control. Destroy the rest.", "Creature"),
        ("Choose a creature at random, then destroy the rest.", "Creature"),
        ("Choose up to one creature. Destroy the rest.", None),
        ("choose a land of each basic land type, then destroy those lands.", None),
    ],
)
def test_rest_destroyed_grammar(text, kind):
    assert rest_destroyed(text) == kind


@pytest.mark.retirement_canary
def test_untyped_enchanted_trigger_canary():
    """Uncontrolled Infestation's "Enchant nonbasic land / When enchanted land
    becomes tapped, destroy it": phase gives the face no ``Enchant`` keyword
    and its trigger watches ``AttachedTo``, untyped. The stage writes Gremlin
    Infestation's ``Typed`` land with ``EnchantedBy``; Kudzu, whose keyword
    types it, is left alone."""
    (rec,) = test_phase_records("Uncontrolled Infestation")
    assert rec["triggers"][0]["valid_card"] == {"type": "AttachedTo"}, (
        "misparsed_shapes untyped enchanted trigger: RETIRE-READY — phase types "
        "the watch. Delete _untyped_enchanted_triggers and this canary."
    )
    assert not any("Enchant" in kw for kw in rec["keywords"] if isinstance(kw, dict))
    fixed = correct_misparsed_shapes(rec)["triggers"][0]["valid_card"]
    assert fixed["type_filters"] == ["Land"]
    assert fixed["properties"] == [{"type": "EnchantedBy"}]
    (kudzu,) = test_phase_records("Kudzu")
    assert correct_misparsed_shapes(kudzu) is kudzu


@pytest.mark.retirement_canary
def test_basic_type_choice_canary():
    """Sundering Titan's "choose a land of each basic land type, then destroy
    those lands": phase parks the choice, so the destroy of its set names no
    type. The stage writes Crush Underfoot's ``TargetOnly`` of lands, chosen
    as the ability resolves."""
    (rec,) = test_phase_records("Sundering Titan")
    assert all(
        t["execute"]["effect"]["type"] == "Unimplemented" for t in rec["triggers"]
    ), (
        "misparsed_shapes basic type choice: RETIRE-READY — phase types the "
        "choice. Delete _parked_basic_type_choices and this canary."
    )
    for trig in correct_misparsed_shapes(rec)["triggers"]:
        head = trig["execute"]
        assert head["effect"]["type"] == "TargetOnly"
        assert head["effect"]["target"]["type_filters"] == ["Land"]
        assert head["target_choice_timing"] == "Resolution"
        assert head["sub_ability"]["effect"]["type"] == "Destroy"


@pytest.mark.retirement_canary
def test_card_zone_recipient_canary():
    """Dead Reckoning's "You may put target creature card from your graveyard
    on top of your library. If you do, ~ deals damage equal to that card's
    power to target creature": phase types the damage on ``ParentTarget``,
    the card in the graveyard. The stage writes Flame Slash's ``Typed``
    creature."""
    (rec,) = test_phase_records("Dead Reckoning")
    damage = rec["abilities"][0]["sub_ability"]["effect"]
    assert damage["target"] == {"type": "ParentTarget"}, (
        "misparsed_shapes card zone recipient: RETIRE-READY — phase types Dead "
        "Reckoning's second target. Delete _card_zone_recipients and this canary."
    )
    fixed = correct_misparsed_shapes(rec)["abilities"][0]["sub_ability"]["effect"]
    assert fixed["target"] == {
        "type": "Typed",
        "type_filters": ["Creature"],
        "controller": None,
        "properties": [],
    }


@pytest.mark.retirement_canary
def test_target_players_board_as_yours_canary():
    """Ember Gale's "Creatures target player controls can't block this turn. ~
    deals 1 damage to each white and/or blue creature that player controls.":
    phase writes the damage's filters ``controller: You`` after a filter of
    ``TargetPlayer``. The stage writes them ``TargetPlayer``; Nature's Will's
    "tap all lands that player controls and untap all lands you control" keeps
    its own "you control"."""
    (rec,) = test_phase_records("Ember Gale")
    arms = rec["abilities"][0]["sub_ability"]["effect"]["target"]["filters"]
    assert {arm["controller"] for arm in arms} == {"You"}, (
        "misparsed_shapes target player's board: RETIRE-READY — phase writes "
        "Ember Gale's filter. Delete the row and this canary."
    )
    fixed = correct_misparsed_shapes(rec)["abilities"][0]["sub_ability"]
    assert {a["controller"] for a in fixed["effect"]["target"]["filters"]} == {
        "TargetPlayer"
    }
    (wills,) = test_phase_records("Nature's Will")
    assert correct_misparsed_shapes(wills) == wills


@pytest.mark.retirement_canary
def test_paid_taps_destroyed_canary():
    """Vodalian War Machine's "When ~ dies, destroy all Merfolk tapped this turn
    to pay for its abilities": phase drops "tapped … to pay" and destroys every
    Merfolk, with no controller. The stage writes the controller its own
    "Tap an untapped Merfolk you control" cost names (``You``)."""
    (rec,) = test_phase_records("Vodalian War Machine")
    (trig,) = rec["triggers"]
    assert trig["execute"]["effect"]["target"].get("controller") is None, (
        "misparsed_shapes paid taps destroyed: RETIRE-READY — phase writes the "
        "destroyed Merfolk's controller. Delete the row and this canary."
    )
    fixed = correct_misparsed_shapes(rec)["triggers"][0]["execute"]["effect"]
    assert fixed["target"]["controller"] == "You"


@pytest.mark.retirement_canary
def test_parked_conjure_to_hand_canary():
    """Key to the Archive's "When ~ enters, draft a card from ~'s spellbook,
    then discard a card": phase parks the clause whole. The stage writes
    phase's own ``DraftFromSpellbook`` into your hand (Arms Scavenger's
    form) with the discard chained after it as phase chains "draw a card,
    then discard a card" (Merfolk Looter); Vodalian Tide Mage's "Conjure a
    duplicate of the chosen creature into your hand" becomes the ``Conjure`` of
    one duplicate of ``ParentTarget`` (Endless Corridor's form)."""
    (rec,) = test_phase_records("Key to the Archive")
    (trig,) = rec["triggers"]
    assert trig["execute"]["effect"]["type"] == "Unimplemented", (
        "misparsed_shapes parked conjure: RETIRE-READY — phase types Key to "
        "the Archive's draft. Delete the row and this canary."
    )
    (fixed,) = correct_misparsed_shapes(rec)["triggers"]
    body = fixed["execute"]
    assert body["effect"] == {
        "type": "DraftFromSpellbook",
        "destination": "Hand",
        "tapped": False,
        "selection": "Draft",
    }
    looter = test_phase_records("Merfolk Looter")[0]["abilities"][0]["sub_ability"]
    assert body["sub_ability"] == looter
    (mage,) = test_phase_records("Vodalian Tide Mage")
    (conjure,) = [
        b["sub_ability"]["effect"]
        for b in (t["execute"] for t in correct_misparsed_shapes(mage)["triggers"])
        if b.get("sub_ability")
    ]
    assert conjure["type"] == "Conjure"
    assert conjure["cards"][0]["duplicate_of"] == {"type": "ParentTarget"}
    assert conjure["destination"] == "Hand"


def _parked_digital(rec: dict) -> list[str]:
    """The names of the parked residues among ``rec``'s chains that hold a
    conjure or a draft."""
    out: list[str] = []
    heads = [
        *(rec.get("abilities") or ()),
        *(t["execute"] for t in rec.get("triggers") or ()),
    ]
    for head in heads:
        body = head
        while isinstance(body, dict):
            effect = body.get("effect") or {}
            words = str(effect.get("description") or "").lower()
            if effect.get("type") == "Unimplemented" and (
                "conjur" in words or "draft" in words
            ):
                out.append(str(effect.get("name")))
            body = body.get("sub_ability")
    return out


# invariant: each look-alike stays parked on the base and with the row alike
@pytest.mark.parametrize(
    "name",
    [
        "Boisterous Clique",  # "that player conjures ... into their hand"
        "Razor Demon",  # "target opponent drafts a card"
        "Dragonweave Tapestry",  # "conjure ~'s spellbook into your library"
        "Change the Narrative",  # a random card: phase has no field for it
        "Clone Crafter",  # a duplicate of a random card
        "Agent of Raffine",  # "the top card of their library"
        "Nashi, Illusion Gadgeteer",  # a secret choice heads the clause
        "Soul Servitude",  # after a parked "you may discard a card"
        "Thoughtsteal Sprites",  # a gate phase dropped: "during an opponent's turn"
    ],
)
def test_a_parked_conjure_not_read_whole_stays_parked(name):
    """The row reads only an imperative conjure or draft into your hand, of
    one object an earlier instruction names or a draft, after no parked
    instruction: every other conjure or draft phase parks stays parked."""
    (rec, *_back) = test_phase_records(name)
    assert _parked_digital(correct_misparsed_shapes(rec)) == _parked_digital(rec) != []


@pytest.mark.retirement_canary
def test_one_cast_from_among_canary():
    """Scarlet Witch, Chaotic Avenger's "Then you may cast a Hero or noncreature
    spell from among cards exiled with ~ without paying its mana cost": phase
    types the cast with no ``driver``, as it types "any number of spells". The
    stage writes the window phase writes on Herald of Amity's "You may cast an
    Aura spell from among them without paying its mana cost". Ral, Leyline
    Prodigy's "cast instant and sorcery spells from among them this turn", the
    same structure, is left alone, and so is Forger's Foundry's "any number"."""
    (rec,) = test_phase_records("Scarlet Witch, Chaotic Avenger")
    (trig,) = rec["triggers"]
    cast = trig["execute"]["sub_ability"]["effect"]
    assert cast["type"] == "CastFromZone"
    assert not cast.get("driver"), (
        "misparsed_shapes one cast from among: RETIRE-READY — phase types Scarlet "
        "Witch's limit. Delete the row and this canary."
    )
    (fixed,) = correct_misparsed_shapes(rec)["triggers"]
    (herald,) = test_phase_records("Herald of Amity")
    enters = herald["triggers"][0]["execute"]["sub_ability"]["effect"]
    assert fixed["execute"]["sub_ability"]["effect"] == {
        **cast,
        "driver": enters["driver"],
    }
    assert enters["driver"] == {"ResolutionWindow": {"bounds": {"max_casts": 1}}}
    for name in ("Ral, Leyline Prodigy", "Forger's Foundry"):
        for plural in test_phase_records(name):
            assert correct_misparsed_shapes(plural) == plural


def _retire(name: str) -> str:
    return (
        f"misparsed_shapes: RETIRE-READY — phase types {name}'s line. Delete the row "
        "and this canary."
    )


_ODD = {"type": "ManaValueParity", "parity": {"type": "Fixed", "value": "Odd"}}
_EVEN = {"type": "ManaValueParity", "parity": {"type": "Fixed", "value": "Even"}}


@pytest.mark.retirement_canary
def test_odd_mana_value_damage_source_canary():
    """ "A source you control with an odd mana value": phase drops the whole source."""
    name = "Obosh, the Preypiercer"
    (rec,) = test_phase_records("Obosh, the Preypiercer")
    assert "damage_source_filter" not in rec["replacements"][0], _retire(name)
    (fixed,) = correct_misparsed_shapes(rec)["replacements"]
    assert fixed["damage_source_filter"] == {
        "type": "Typed",
        "type_filters": [],
        "controller": "You",
        "properties": [_ODD],
    }


@pytest.mark.retirement_canary
def test_damage_dealt_to_itself_canary():
    """ "Damage to this creature, it deals double": phase names no recipient."""
    name = "Goldnight Castigator"
    (rec,) = test_phase_records("Goldnight Castigator")
    assert rec["replacements"][1].get("valid_card") is None, _retire(name)
    assert "damage_target_filter" not in rec["replacements"][1], _retire(name)
    you, itself = correct_misparsed_shapes(rec)["replacements"]
    assert you == rec["replacements"][0]
    assert itself["valid_card"] == {"type": "SelfRef"}


@pytest.mark.retirement_canary
def test_opponents_cant_block_canary():
    """ "Your opponents can't block with creatures with even mana values": phase puts
    the restriction on the card itself."""
    name = "Void Winnower"
    (rec,) = test_phase_records("Void Winnower")
    casts, blocks = rec["static_abilities"]
    assert blocks["affected"] == {"type": "SelfRef"}, _retire(name)
    kept, fixed = correct_misparsed_shapes(rec)["static_abilities"]
    assert kept == casts
    assert fixed["affected"] == {
        "type": "Typed",
        "type_filters": ["Creature"],
        "controller": "Opponent",
        "properties": [_EVEN],
    }
