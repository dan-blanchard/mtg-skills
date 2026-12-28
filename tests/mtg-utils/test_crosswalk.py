"""Stage-2 gate for the Layer-2 concept overlay + first concept batch (ADR-0035).

The crosswalk is ADDITIVE — nothing in production reads it; these tests are the
shipped deliverable. They run CI-safe off the committed card snapshot (each card's
raw phase ``card-data.json`` face records, served by ``testkit.test_phase_records``
— ADR-0056 merged the suite's own ``crosswalk_fixture_cards.json`` into it) and the
committed mirror schema (``phase_mirror_schema.json``): strict-load each record →
build the concept overlay → derive the ported Signals — with **no** bulk / sidecar /
phase / network.

The baked granularity fixtures are load-bearing: a flat-overlay regression (one
that collapsed the per-ability / whole-card join structure) fails these loud.

  * **(a) per-ability sibling co-occurrence** — Psychic Frog & Nezahal are no
    loot (their draw and discard live in DIFFERENT ability units, and the
    discard is a cost), while Faithless Looting / The Locust God (draw + discard
    in one unit) are; the two fire ``discard_makers`` through its discard-cost
    arm instead.
  * **(b) per-ability aggregation** — the animate-land split-subject (Natural
    Emergence / Sylvan Advocate) reconstructs ``land_creatures_matter``; the
    symmetric all-lands animate (Living Plane) is correctly scoped out.
  * **(c) whole-card reconciliation** — a spell-copier (Twincast) cross-opens
    ``spellcast_matters`` LOW.
"""

from __future__ import annotations

import copy
from collections.abc import Callable
from dataclasses import replace
from functools import lru_cache
from itertools import pairwise

import pytest

from mtg_utils._analysis.lanes import (
    SERVED_SIGNAL_KEYS,
    extract_crosswalk_signals,
)
from mtg_utils._analysis.lanes.graveyard_lifeloss import self_mill_fill
from mtg_utils._analysis.signal_trees import as_signal_tree
from mtg_utils._card_ir.branches import apply_misreads
from mtg_utils._card_ir.crosswalk import (
    CIRCLED_COLORS_RESIDUE,
    OTHER,
    PARTNER_GROUPS_PHASE_COLLAPSES,
    AbilityUnit,
    ConceptTree,
    build_concept_tree,
    deals_its_own_power,
    filter_subtypes,
    iter_granted_triggers,
    lost_pile_count,
    quantity_referent,
    reads,
    replacement_event_tag,
    replacement_token_types,
    tag_of,
    token_doubler_kinds,
)
from mtg_utils._card_ir.mirror.build import load_committed_schema
from mtg_utils._card_ir.mirror.loader import strict_load_card
from mtg_utils._card_ir.overlay_corrections import (
    SubstratePurityError,
    _assert_substrate_pure,
    _l1_identity,
    _l1_nodes,
    apply_overlay_corrections,
    l1_bytes,
)
from mtg_utils._card_ir.shape_compat import restore_renamed_shapes
from mtg_utils._card_ir.trees import (
    _face_names,
    _text_only_trees,
    corrected_record,
    drifted_faces,
    face_tree,
    trees_for,
)
from mtg_utils.testkit import (
    snapshot_records,
    test_card,
    test_phase_records,
    test_signals,
)


def _record(name: str, face: str | None = None) -> dict:
    """The raw phase face record a test reads for *name*: the record for *face*
    when given, else the record named *name* (a single-face card, or one face of
    a multi-face card named by that face — ``"Howlpack Alpha"``), else the front
    face of an ``"A // B"`` name. *face* is for a back face whose own name is
    another real card's (``Yavimaya Bloomsage // Channel``'s "Channel")."""
    records = test_phase_records(name)
    for want in (face or name, name.split(" // ", maxsplit=1)[0]):
        for rec in records:
            if rec.get("name") == want:
                return rec
    raise KeyError(f"no phase record for face {face or name!r} of {name!r}")


def _kw(name: str) -> frozenset[str]:
    """The card's real Scryfall keyword array (the mill_makers field-lookup source).

    Not in the phase typed substrate (phase carries no ``Mill`` keyword), so it
    comes off the card's snapshot record — the same array production reads off
    the bulk record. Absent == no keywords.
    """
    return frozenset(test_card(name).get("keywords") or ())


@lru_cache(maxsize=1)
def _schema():
    return load_committed_schema()


def _raw_tree(name: str, face: str | None = None) -> ConceptTree:
    """The RAW overlay tree (no corrections, no synthesis) — for the tests OF the
    correction stage itself."""
    # as ``trees.face_tree`` loads it
    rec = restore_renamed_shapes(apply_misreads(_record(name, face)))
    root = strict_load_card(rec, _schema(), name=rec["name"])
    return build_concept_tree(root, name=rec["name"])


def _tree(name: str, face: str | None = None) -> ConceptTree:
    """The SIGNAL tree for a card's face (ADR-0047: corrections + synthesis applied
    once, at the seam the lanes read — a lane never re-applies a stage)."""
    return as_signal_tree(_raw_tree(name, face))


def _idents(name: str, face: str | None = None) -> set[tuple[str, str, str]]:
    return {
        (s.key, s.scope, s.subject)
        for s in extract_crosswalk_signals(_tree(name, face), keywords=_kw(name))
    }


def _idents_as_typed(
    name: str, write: Callable[[dict], None], face: str | None = None
) -> set[tuple[str, str, str]]:
    """The signals of *name* with a clause phase parks or drops written in phase's
    own typed form: ``write`` changes a copy of the real record, which is then
    corrected, loaded and read as production does."""
    rec = copy.deepcopy(_record(name, face))
    write(rec)
    root = strict_load_card(corrected_record(rec), _schema(), name=rec["name"])
    tree = as_signal_tree(build_concept_tree(root, name=rec["name"]))
    return {
        (s.key, s.scope, s.subject)
        for s in extract_crosswalk_signals(tree, keywords=_kw(name))
    }


def _keys(name: str, face: str | None = None) -> set[str]:
    return {k for k, _s, _su in _idents(name, face)}


def _cheat_subjects_of(name: str, face: str | None = None) -> set[str]:
    """The subjects of *name*'s ``cheat_into_play|you`` signals: the card
    types its put cheats in, one signal per type ("" — a put that names no
    single type: a named tutor, "a permanent card", or a put a
    tree-synthesis arm stands in for)."""
    return {
        su
        for k, sc, su in _idents(name, face)
        if k == "cheat_into_play" and sc == "you"
    }


def _text_only_face_tree(name: str, face: str) -> ConceptTree:
    """The W2c text-only tree production builds for *name*'s phase-missing *face*
    (an Aftermath back half phase never emits a record for): the real card's
    bulk face through ``_text_only_trees``, against the real phase records — so
    the face text, mana cost and oracle_id are the card's, never typed in."""
    record = test_card(name)
    trees = _text_only_trees(
        record, _face_names(test_phase_records(name)), oracle_id=record["oracle_id"]
    )
    (tree,) = (t for t in trees if t.name == face)
    return tree


def _corpus() -> list[tuple[str, dict]]:
    """Every raw phase face record in the snapshot, with its card's name."""
    return [
        (record["name"], rec)
        for record in snapshot_records()
        for rec in test_phase_records(record["name"])
    ]


# ── framework: tree-preserving overlay + lossless "other" ─────────────────────


def test_overlay_is_tree_preserving_with_typed_units():
    """Every unit is an AbilityUnit hanging off a verbatim typed node."""
    tree = _tree("Krenko, Mob Boss")
    assert tree.units, "expected at least one ability unit"
    for unit in tree.units:
        assert isinstance(unit, AbilityUnit)
        assert unit.origin in ("ability", "trigger", "static", "replacement")
        # the unit carries the verbatim typed node (round-trips losslessly)
        assert (
            unit.node.to_dict()
            == _record("Krenko, Mob Boss")[
                {
                    "ability": "abilities",
                    "trigger": "triggers",
                    "static": "static_abilities",
                    "replacement": "replacements",
                }[unit.origin]
            ][unit.index]
        )


def test_other_concept_carries_verbatim_typed_node():
    """An unrecognized effect decorates as ``OTHER`` carrying its verbatim node."""
    # Krenko's tap activation makes a Token (recognized); its activation cost / any
    # non-batch effect carries through as OTHER. Find one and assert losslessness.
    tree = _tree("Nezahal, Primal Tide")
    others = [c for c in tree.iter_concepts() if c.concept == OTHER]
    assert others, "expected at least one carried-verbatim 'other' concept"
    for c in others:
        # the carried node is the verbatim typed instance — to_dict round-trips
        assert isinstance(c.node.to_dict(), dict)


def test_make_token_is_subject_bearing():
    """A creature-token effect surfaces the token's types on its concept node."""
    tree = _tree("Krenko, Mob Boss")
    toks = tree.effect_concepts("make_token")
    assert toks
    assert "Goblin" in toks[0].subject


# ── Batch 2 framework capabilities (new typed reads) ──────────────────────────


def test_card_types_whole_card_type_read():
    """The card's own core types ride the tree (is-creature / is-land gates)."""
    assert _tree("Sol Ring").is_type("Artifact")
    assert _tree("Command Tower").is_type("Land")
    assert _tree("Blood Artist").is_type("Creature")
    assert not _tree("Sol Ring").is_type("Land")


def test_filter_predicate_token_survives():
    """``filter_predicates`` surfaces the ``Token`` predicate off a typed filter —
    the read tokens_matter gates on (distinct from the Creature type word)."""
    from mtg_utils._card_ir.crosswalk import filter_predicates

    tree = _tree("Intangible Virtue")
    static = next(u for u in tree.units if u.origin == "static")
    preds = filter_predicates(static.node.affected)
    assert "Token" in preds
    assert "Creature" in static.statics[0].subject  # type word ≠ predicate


def test_trigger_subject_reads_watched_object():
    """``trigger_subject`` reads the watched OBJECT's types; a bare self-death is
    empty (the death-vs-self-death gate)."""
    from mtg_utils._card_ir.crosswalk import trigger_subject

    cobra = _tree("Lotus Cobra")
    land_trig = next(u for u in cobra.units if u.trigger_event == "enters")
    assert "Land" in trigger_subject(land_trig.node)
    solemn = _tree("Solemn Simulacrum")
    death = next(u for u in solemn.units if u.trigger_event == "dies")
    assert trigger_subject(death.node) == ()  # bare SelfRef


def test_change_zone_dirs_reads_origin_destination():
    """``change_zone_dirs`` exposes a ChangeZone EFFECT's (origin, destination) —
    reanimation reads (Graveyard, Battlefield)."""
    from mtg_utils._card_ir.crosswalk import change_zone_dirs

    tree = _tree("Sheoldred, Whispering One")
    cz = next(c for c in tree.effect_concepts("change_zone"))
    assert change_zone_dirs(cz.node) == ("Graveyard", "Battlefield")


# ── granularity (a): per-ability sibling co-occurrence (discard_makers) ────────


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Faithless Looting", True),  # draw + discard in ONE ability unit
        ("The Locust God", True),  # activated loot: draw effect + discard
        # Draw TRIGGER + discard COST in different units: no loot, but the
        # "Discard a card:" cost you pay makes a discard (the cost arm).
        ("Psychic Frog", True),
        ("Nezahal, Primal Tide", True),
    ],
)
def test_discard_makers_per_ability_co_occurrence(name, should_fire):
    assert (("discard_makers", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    "name",
    [
        "Fauna Shaman",  # "{G}, {T}, Discard a creature card:"
        "Lion's Eye Diamond",  # "Discard your hand, Sacrifice this artifact:"
        "Amok",  # "{1}, Discard a card at random:" (CR 701.9b)
        "Raffine's Informant",  # "it connives" (CR 701.50a)
        "Security Bypass",  # a granted connive
    ],
)
def test_discard_makers_reads_discard_costs_and_connive(name):
    """A discard cost you pay makes a discard each time you pay it, a random
    one included; connive is a draw then a discard (CR 701.50a: "that
    permanent's controller draws a card, then discards a card")."""
    assert ("discard_makers", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        "Krosan Tusker",  # cycling's "Discard this card" is the cycling lanes'
        "Mind Rot",  # the opponent discards: opponent_discard
        "Skull Rend",  # "Those players each discard two cards at random."
        # A forced payment to keep the permanent, not a discard a deck is
        # built on (the upkeep-payment verdict): echo's "Discard a card"
        # (CR 702.30a) and "sacrifice it unless you discard a creature card".
        "Deepcavern Imp",
        "Hidden Horror",
        "Avatar of Discord",
    ],
)
def test_discard_makers_skips_cycling_opponent_and_forced_discards(name):
    assert "discard_makers" not in _keys(name)


@pytest.mark.parametrize("name", ["Rona, Sheoldred's Faithful", "Alien Symbiosis"])
def test_discard_outlet_reads_a_graveyard_cast_discard(name):
    """A graveyard cast "by discarding a card in addition to paying its other
    costs": the discard is a cost you choose to pay and aim (CR 601.2f), so the
    card is an outlet."""
    idents = _idents(name)
    assert ("discard_outlet", "you", "") in idents
    assert ("discard_makers", "you", "") in idents


def test_psychic_frog_draw_and_discard_are_in_different_units():
    """The structural guard a flat overlay would break: Psychic Frog's draw is a
    trigger-unit effect and its discard is an activation COST of another unit —
    never co-located, so the per-ability gate cannot fire."""
    tree = _tree("Psychic Frog")
    draw_units = [u for u in tree.units if u.has_effect("draw")]
    disc_effect_units = [u for u in tree.units if u.effect_concepts("discard")]
    assert draw_units, "Psychic Frog draws on combat damage"
    assert not disc_effect_units, "Psychic Frog's discard is a cost, not an effect"
    # the discard IS present — as a cost-role concept on a different unit
    disc_costs = [c for u in tree.units for c in u.costs if c.concept == "discard"]
    assert disc_costs, "the discard is preserved as a cost-role concept"


# ── what "those" names: the group an instruction chose ─────────────────────────


@pytest.mark.parametrize(
    ("name", "effect", "choice", "count"),
    [
        # "choose up to one Equipment attached to that creature", then destroyed
        ("Light of Judgment", "DestroyAll", "ChooseObjectsIntoTrackedSet", 1),
        # "Choose two target creatures controlled by different players."
        ("Run Away Together", "Bounce", "TargetOnly", 2),
        # "each player chooses up to one permanent …"
        ("The Legend of Yangchen", "ChangeZoneAll", "ChooseFromZone", 1),
        # "Their controller chooses and sacrifices one of them. Return the other":
        # the sacrifice between them split the set
        ("Barrin's Spite", "Bounce", None, None),
    ],
)
def test_chosen_group_is_the_choice_a_tracked_set_names(name, effect, choice, count):
    ((unit, node),) = (
        (unit, c.node)
        for unit in _tree(name).units
        for c in unit.effects
        if tag_of(c.node) == effect and tag_of(c.node.target) == "TrackedSet"
    )
    found = reads.chosen_group(unit, node)
    assert tag_of(found) == choice
    if choice is not None:
        assert reads.chosen_filter(found) is not None
        assert reads.chosen_count(unit.node, found) == count


def _typed(*types: str, controller: str | None = None) -> dict:
    return {
        "type": "Typed",
        "type_filters": list(types),
        "controller": controller,
        "properties": [],
    }


def _instruction(effect: dict, **fields: object) -> dict:
    """One instruction's body as phase writes it."""
    return {
        "kind": "Spell",
        "effect": effect,
        "cost": None,
        "sub_ability": None,
        "duration": None,
        "description": None,
        "target_prompt": None,
        "condition": None,
        "optional_targeting": False,
        "optional": False,
        "forward_result": False,
        **fields,
    }


def _in_turn(*bodies: dict) -> dict:
    """The bodies as one chain, each the next one's sibling."""
    for body, after in pairwise(bodies):
        body["sub_ability"] = after
        after["sub_link"] = "SequentialSibling"
    return bodies[0]


def _choose(filt: dict, *, least: int, most: int | None) -> dict:
    """Phase's choice into the tracked set (Duneblast's node)."""
    return _instruction(
        {
            "type": "ChooseObjectsIntoTrackedSet",
            "chooser": {"type": "Controller"},
            "filter": filt,
            "min": least,
            "max": most,
        }
    )


_THOSE = {"type": "TrackedSet", "id": 0}


def _grant(*mods: dict) -> dict:
    """ "Those creatures … until end of turn" as phase types it."""
    static = {
        "mode": "Continuous",
        "affected": _THOSE,
        "modifications": list(mods),
        "condition": None,
        "affected_zone": None,
        "effect_zone": None,
        "active_zones": [],
        "characteristic_defining": False,
        "description": None,
    }
    return _instruction(
        {
            "type": "GenericEffect",
            "static_abilities": [static],
            "duration": "UntilEndOfTurn",
            "target": None,
        },
        duration="UntilEndOfTurn",
    )


@pytest.mark.parametrize(
    ("lands", "controller", "fires"),
    [
        (4, "TargetOpponent", True),
        # invariant: three lands are not "four or more lands per player"
        (3, "TargetOpponent", False),
        # invariant: only your own lands deny nobody
        (4, "You", False),
    ],
)
def test_mass_land_denial_reads_the_lands_chosen_for_the_destroy(
    lands, controller, fires
):
    """Burning of Xinye's "target opponent destroys four lands they control", as a
    choice of the lands and a destroy of the set."""

    def write(rec: dict) -> None:
        most = {"type": "Fixed", "value": lands}
        rec["abilities"][0] = _in_turn(
            _instruction(
                {"type": "TargetOnly", "target": _typed("Land", controller=controller)},
                multi_target={"min": lands, "max": most},
                target_choice_timing="Resolution",
            ),
            _instruction(
                {"type": "DestroyAll", "target": _THOSE, "cant_regenerate": False}
            ),
        )

    idents = _idents_as_typed("Burning of Xinye", write)
    assert (("mass_land_denial", "each", "destroy") in idents) is fires


# invariant: a signal phase's text gave no lane, and the typed condition gives none
def test_enchanted_creature_is_no_crowd_and_a_count_of_equipped_ones_is():
    """ "As long as you control enchanted creature" asks for one creature; "the number
    of equipped creatures you control" counts them."""
    idents = _idents_as_typed("Mishra's Domination", lambda _rec: None)
    assert "creatures_matter" not in {key for key, _scope, _subject in idents}
    assert "creatures_matter" in _keys("Barret Wallace")


def test_a_boost_of_the_chosen_creatures_lands_on_them():
    """Spry and Mighty: "Choose exactly two creatures you control. You draw X cards
    and the chosen creatures get +X/+X and gain trample until end of turn"."""
    amount = {"type": "Ref", "qty": {"type": "Variable", "name": "X"}}

    def write(rec: dict) -> None:
        rec["abilities"][0] = _in_turn(
            _choose(_typed("Creature", controller="You"), least=2, most=2),
            _instruction(
                {"type": "Draw", "count": amount, "target": {"type": "Controller"}},
            ),
            _grant(
                {"type": "AddDynamicPower", "value": amount},
                {"type": "AddDynamicToughness", "value": amount},
                {"type": "AddKeyword", "keyword": "Trample"},
            ),
        )

    idents = _idents_as_typed("Spry and Mighty", write)
    assert ("effect_boost", "you", "") in idents
    assert ("team_boost_or_grant", "you", "trample") in idents


@pytest.mark.parametrize(
    ("controller", "fires"),
    [
        (None, True),
        # invariant: a keyword for an opponent's creatures is no grant to yours
        ("Opponent", False),
    ],
)
def test_a_keyword_for_the_chosen_creatures_is_a_grant_to_yours(controller, fires):
    """Sigarda's Vanguard: "choose any number of creatures with different powers.
    Those creatures gain double strike until end of turn" — no targets (CR
    115.10a), and never the whole team's evasion or shield."""

    def write(rec: dict) -> None:
        rec["triggers"][0]["execute"] = _in_turn(
            _choose(_typed("Creature", controller=controller), least=0, most=None),
            _grant({"type": "AddKeyword", "keyword": "DoubleStrike"}),
        )

    idents = _idents_as_typed("Sigarda's Vanguard", write)
    assert (("team_boost_or_grant", "you", "double strike") in idents) is fires
    assert ("keyword_grant_target", "you", "double strike") not in idents


@pytest.mark.parametrize(
    ("between", "fires"),
    [
        ({"type": "Draw", "count": {"type": "Fixed", "value": 1}}, True),
        # another creature named since: "it" is that one, and no set
        ({"type": "Pump", "target": _typed("Creature", controller="You")}, False),
    ],
)
def test_it_names_the_chosen_set_until_another_object_is_named(between, fires):
    """Sigarda's Vanguard as printed, whose "those creatures" phase writes as the parent
    of the grant, with an instruction put between the choice and the grant."""
    plus = {"type": "Fixed", "value": 1}
    given = {
        "Draw": {"target": {"type": "Controller"}},
        "Pump": {"power": plus, "toughness": plus},
    }[between["type"]]

    def write(rec: dict) -> None:
        grant = _grant({"type": "AddKeyword", "keyword": "DoubleStrike"})
        grant["effect"]["static_abilities"][0]["affected"] = {"type": "ParentTarget"}
        rec["triggers"][0]["execute"] = _in_turn(
            _choose(_typed("Creature", controller=None), least=0, most=None),
            _instruction({**between, **given}),
            grant,
        )

    idents = _idents_as_typed("Sigarda's Vanguard", write)
    assert (("team_boost_or_grant", "you", "double strike") in idents) is fires


# invariant: no read was missing for phase's own condition on a revealed card
def test_a_kill_told_by_the_revealed_card_takes_the_enchanted_creature():
    """Paroxysm: "that player reveals the top card of their library. If that card is
    a land card, destroy that creature." With phase's own condition on the
    revealed card, the land is what is asked, never what is destroyed."""

    def write(rec: dict) -> None:
        kill = rec["triggers"][0]["execute"]["sub_ability"]
        kill["condition"] = {"type": "RevealedHasCardType", "card_types": ["Land"]}

    idents = _idents_as_typed("Paroxysm", write)
    assert {("removal", "you", ""), ("removal", "you", "target")} <= idents
    assert "land_destruction" not in {key for key, _scope, _subject in idents}


# ── whose card in exile is given suspend ───────────────────────────────────────


@pytest.mark.parametrize(
    ("owner", "without", "yours"),
    [
        ("You", "Land", True),
        # invariant: an opponent's card is no creature spell of yours
        ("Opponent", "Land", False),
        (None, "Land", True),  # as our own parser reads the card
        ("You", "Creature", False),  # invariant: "target noncreature card"
    ],
)
def test_a_card_in_exile_given_suspend_is_its_owners(owner, without, yours):
    """Soovril: "put two time counters on target nonland card in exile that was put
    there from your graveyard this turn ... it gains suspend". A card in exile has
    an owner and no controller (CR 108.4); a creature spell cast by suspend gains
    haste (CR 702.62a). Phase drops whose graveyard, and our own parser adds it."""
    rec = copy.deepcopy(_record("Soovril, Patient Antiquarian"))
    target = rec["abilities"][0]["effect"]["target"]
    target["type_filters"] = ["Card", {"Non": without}]
    if owner:
        target["properties"].append({"type": "Owned", "controller": owner})
    root = strict_load_card(corrected_record(rec), _schema(), name=rec["name"])
    tree = build_concept_tree(root, name=rec["name"])
    assert any(reads.suspends_own_card(unit) for unit in tree.units) is yours


# ── granularity (b): per-ability aggregation (animate-land split-subject) ──────


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Sylvan Advocate", True),  # dual Land+Creature subject anthem
        ("Natural Emergence", True),  # your-lands animator (static AddType Creature)
        ("Living Plane", False),  # symmetric ALL-lands animate — scoped out
    ],
)
def test_land_creatures_matter_aggregation(name, should_fire):
    assert ("land_creatures_matter" in _keys(name)) is should_fire


@pytest.mark.parametrize(
    "name",
    [
        "Badgermole",  # first-class Animate node (earthbend — Land you control)
        "Awakener Druid",  # threaded one-shot ("target Forest becomes a creature")
    ],
)
def test_land_creatures_matter_animator_alignment(name):
    """recall-completion b2 (ADR-0034): align the you-scoped land animator with the
    land_protection breadth. The static-only ``_is_creature_animator`` missed the
    first-class ``Animate`` EFFECT node (Badgermole's earthbend) and the threaded
    one-shot animate (Awakener Druid) — both turn YOUR land into a creature, the same
    land-creatures payoff land_protection already caught (CR 305 / 110.1)."""
    assert ("land_creatures_matter", "you", "animator") in _idents(name)


# ADR-0038 W3 batch 4 (lands-and-ramp cluster): the mass-static / threaded
# search-chain animator additions. Verified CR: 305.7 ("setting a land's
# subtype doesn't add or remove any card types [such as creature]"),
# 110.1 (permanent), 305 / 110.1 (land + creature generally).
@pytest.mark.parametrize(
    "name",
    [
        "Rude Awakening",  # Entwine mode: mass static, affected controller='You'
        "Rampaging Growth",  # ParentTarget-threaded search-then-animate chain
    ],
)
def test_land_creatures_matter_mass_and_threaded_search_animate(name):
    assert ("land_creatures_matter", "you", "animator") in _idents(name)


def test_land_creatures_matter_excludes_land_type_only_change():
    """Dryad of the Ilysian Grove: "Lands you control are every basic land type
    in addition to their other types" changes land SUBTYPE only — no Creature
    type is ever added (CR 305.7). Not a land-creatures anthem/animator, even
    though the card's OTHER ability ("play an additional land") legitimately
    fires ``landfall``."""
    assert "land_creatures_matter" not in _keys("Dryad of the Ilysian Grove")


# ── ADR-0039 W7: landfall promotion (3 ledgered bridges + adjudicated shed
#    classes, PROMOTED — live_only == exactly the sheds below) ─────────────────


def test_land_creatures_matter_subtype_animate_bridge():
    """Ambush Commander: "Forests you control are 1/1 green Elf creatures
    that are still lands." — the subtype (not core-type) mass land-animate
    (CR 305.6/305.7/613.1d). MEMBERSHIP pin, mechanism history: ledgered
    bridge (ADR-0039 W7) → ``tree_synthesis`` sweep arm (task #82) →
    STRUCTURAL at the phase v0.23.0 bump (task #84: the line parses as a
    real SetPT+AddType static the lane's set_pt read sees; the sweep arm
    retired with an empty re-census)."""
    assert ("land_creatures_matter", "you", "animator") in _idents("Ambush Commander")


@pytest.mark.parametrize(
    "name",
    [
        "Primal Adversary",  # deferred repeat-count "up to that many lands..."
        "Sage of the Maze",  # X/X formula embedded in a single-target animate
    ],
)
def test_land_creatures_matter_dynamic_animate_bridge(name):
    """A dynamic-value land-animate clause (deferred repeat-count / X/X
    formula) parks wholesale as Unimplemented, closed via a typed
    ``tree_synthesis`` sweep arm (CR 107.3/613.1d/613.4; ADR-0039 task #82;
    formerly the ``land_creatures_dynamic_animate_dropped`` bridge)."""
    assert ("land_creatures_matter", "you", "animator") in _idents(name)


# invariant: the signal a ledger row gave, from the typed condition now
def test_land_creatures_matter_reads_a_condition_our_parser_types():
    """Earth Rumble Wrestlers: "...as long as you control a land creature or
    a land entered the battlefield under your control this turn"; phase leaves the
    condition as text, our own parser types both sides (CR 305/110.1)."""
    idents = _idents_as_typed("Earth Rumble Wrestlers", lambda _rec: None)
    assert ("land_creatures_matter", "you", "") in idents


@pytest.mark.parametrize(
    ("types", "controller", "fires"),
    [
        # "as long as you control a land creature"
        ((("Creature", "Land"),), "You", True),
        # invariant: "a creature or land you control" names no land creature
        ((("Creature",), ("Land",)), "You", False),
        # invariant: "as long as an opponent controls a land creature"
        ((("Creature", "Land"),), "Opponent", False),
    ],
)
def test_land_creatures_matter_reads_a_gate_by_its_leaves(types, controller, fires):
    """Earth Rumble Wrestlers' "as long as you control a land creature or a land
    entered the battlefield under your control this turn", as phase types an Or of
    two checks (no card's gate names a land creature in phase's own records)."""
    arms = [_typed(*arm, controller=controller) for arm in types]
    entered = {
        "type": "ZoneChangeCountThisTurn",
        "from": None,
        "to": "Battlefield",
        "filter": _typed("Land", controller="You"),
    }

    def write(rec: dict) -> None:
        rec["static_abilities"][0]["condition"] = {
            "type": "Or",
            "conditions": [
                {
                    "type": "IsPresent",
                    "filter": arms[0]
                    if len(arms) == 1
                    else {"type": "Or", "filters": arms},
                },
                {
                    "type": "QuantityComparison",
                    "lhs": {"type": "Ref", "qty": entered},
                    "comparator": "GE",
                    "rhs": {"type": "Fixed", "value": 1},
                },
            ],
        }

    idents = _idents_as_typed("Earth Rumble Wrestlers", write)
    assert (("land_creatures_matter", "you", "") in idents) is fires


@pytest.mark.parametrize("name", ["Faerie Conclave", "Mutavault"])
def test_land_creatures_matter_manland_is_only_the_self_subject(name):
    """A manland's self-animate opens no land-creatures theme — a utility
    land-into-creature isn't a build-around "theme" the way an anthem/maker is
    (CR 305/110.1); see :func:`_land_protection`'s own structural read of the
    SAME shape. The manland itself is the theme's body: the page-only ``self``
    subject."""
    lc = {i for i in _idents(name) if i[0] == "land_creatures_matter"}
    assert lc == {("land_creatures_matter", "you", "self")}
    assert ("land_protection", "you", "") in _idents(name)


@pytest.mark.parametrize("name", ["Genju of the Cedars"])
def test_land_creatures_matter_excludes_genju(name):
    """The Genju cycle's Aura-granted animation of the enchanted land is the
    same utility case, and the Aura is no land: no land-creatures ident."""
    assert "land_creatures_matter" not in _keys(name)
    assert ("land_protection", "you", "") in _idents(name)


def test_land_creatures_matter_yedora_land_making_recursion():
    """Yedora, Grave Gardener returns a dying creature as a face-down FOREST
    LAND — a ONE-SHOT land-MAKING recursion that fuels a land-animator
    payoff elsewhere in the deck (Living Plane, Life and Limb), a genuine
    ``land_creatures_matter`` member (CR 707.9/305). The STATIC reverse
    animator (Ashaya's "creatures you control are Forest lands...") is a
    DIFFERENT, excluded shape — see the exclusion test below."""
    assert ("land_creatures_matter", "you", "") in _idents("Yedora, Grave Gardener")


def test_land_creatures_matter_excludes_static_reverse_animator():
    """Ashaya's static "Nontoken creatures you control are Forest lands..."
    keeps your CREATURES alive as lands continuously — a utility-land
    protection case, not a build-around anthem (CR 305/110.1); distinct
    from Yedora's one-shot land-making recursion above."""
    assert "land_creatures_matter" not in _keys("Ashaya, Soul of the Wild")


def test_land_creatures_matter_excludes_symmetric_mass_animate():
    """A SYMMETRIC/any-controller mass animate (Natural Affinity — affected
    controller ``None``) is a versatile removal/tempo tool, not a
    self-directed build-around (CR 613.1d)."""
    assert "land_creatures_matter" not in _keys("Natural Affinity")


def test_land_creatures_matter_targetplayer_chosen_mass_animate():
    """Jolrael, Empress of Beasts: "All lands target player controls
    become 3/3 creatures..." is still YOUR OWN spell — the recipient is
    chosen at activation, not symmetric — corpus-verified narrow (the sole
    commander-legal TargetPlayer-controller mass Land→Creature static)."""
    assert ("land_creatures_matter", "you", "animator") in _idents(
        "Jolrael, Empress of Beasts"
    )


@pytest.mark.parametrize(
    "name",
    [
        "Orcish Farmer",  # "Target land becomes a Swamp" — bare type change
        "Realmwright",  # "Lands you control are the chosen type ..."
        "Leyline of the Guildpact",  # "...are every basic land type ..."
    ],
)
def test_land_creatures_matter_excludes_land_type_change_more(name):
    """The SAME Dryad-of-the-Ilysian-Grove over-fire class (CR 305.7): a
    land TYPE/subtype change with no Creature type ever added is a
    different mechanic entirely, not an anthem/animator."""
    assert "land_creatures_matter" not in _keys(name)


@pytest.mark.parametrize(
    "name",
    ["Consuming Sinkhole", "Bumi Bash"],
)
def test_land_creatures_matter_excludes_removal_naming_land_creature(name):
    """A REMOVAL spell whose target filter merely NAMES a land creature
    ("Exile target land creature" / "Destroy target land creature or
    nonbasic land") is not an anthem/animator."""
    assert "land_creatures_matter" not in _keys(name)


def test_land_creatures_matter_excludes_disjunctive_copy_target():
    """Relm's Sketching: "Create a token that's a copy of target artifact,
    creature, or land" lists Land and Creature as ALTERNATIVES, not a dual
    type — not a dual Land+Creature subject."""
    assert "land_creatures_matter" not in _keys("Relm's Sketching")


def test_land_creatures_matter_excludes_unrelated_landfall_toggle():
    """Hidden Stag toggles itself between Enchantment and Creature keyed off
    LANDFALL triggers — it never itself has the Land type, so a land never
    becomes a creature here; a legacy text-mention over-fire."""
    assert "land_creatures_matter" not in _keys("Hidden Stag")


# ── granularity (c): whole-card reconciliation (spell-copy → spellcast) ────────


@pytest.mark.parametrize("name", ["Twincast", "Thousand-Year Storm"])
def test_spell_copy_cross_opens_spellcast(name):
    idents = _idents(name)
    assert ("spell_copy_makers", "you", "") in idents
    assert ("spellcast_matters", "you", "") in idents


def test_a_copy_of_a_stack_ability_is_not_a_spell_copy():
    """phase's CopySpell covers spells and abilities alike; a copy of an ability
    is an ability, never a spell (CR 707.10), so a CopySpell of a StackAbility
    decorates as ``copy_ability`` (Strionic Resonator) and only a spell's copy as
    ``copy_spell`` (Twincast); Lithoform Engine's three modes carry both."""
    resonator = _tree("Strionic Resonator")
    assert resonator.has_effect("copy_ability")
    assert not resonator.has_effect("copy_spell")
    lithoform = _tree("Lithoform Engine")
    assert lithoform.has_effect("copy_ability")
    assert lithoform.has_effect("copy_spell")
    twincast = _tree("Twincast")
    assert twincast.has_effect("copy_spell")
    assert not twincast.has_effect("copy_ability")


def test_reconciliation_only_fires_with_spell_copy():
    """A card with no spell-copier does not get the spellcast cross-open."""
    assert "spellcast_matters" not in _keys("Thassa's Oracle")


# ── the remaining batch concepts ──────────────────────────────────────────────


@pytest.mark.parametrize("name", ["Thassa's Oracle", "Door to Nothingness"])
def test_win_lose_game_terminal_effect(name):
    assert ("win_lose_game", "any", "") in _idents(name)


def test_token_maker_subject_resolution():
    assert ("token_maker", "you", "Goblin") in _idents("Krenko, Mob Boss")
    assert ("token_maker", "you", "Insect") in _idents("The Locust God")


def test_token_maker_nested_descent():
    """ADR-0038 W5b: :func:`iter_nested_token_effects` reaches a make_token
    effect buried inside a granted static/triggered ability the flat per-unit
    walk never surfaces as its own unit-level effect — a GrantStaticAbility
    definition (Presence of Gond's Aura grant: "Enchanted creature has '{T}:
    Create a 1/1 green Elf Warrior creature token.'"; Veteran Soldier's
    "Commander creatures you own have '...for each opponent, create a 1/1
    white Soldier creature token...'") and a CreateEmblem (Kiora, the Crashing
    Wave's -5: "You get an emblem with '...create a 9/9 blue Kraken creature
    token.'"). CR 111.2/205.3i."""
    assert ("token_maker", "you", "Warrior") in _idents("Presence of Gond")
    assert ("token_maker", "you", "Soldier") in _idents("Veteran Soldier")
    assert ("token_maker", "you", "Kraken") in _idents("Kiora, the Crashing Wave")


def test_token_maker_detective_singularize_fix():
    """ADR-0038 W5b: ``detective`` is already singular, but the blanket
    ``endswith("ve")`` stemming rule in ``_singularize`` mis-derived it as
    "detectif" (matching the "Wolves" -> "Wolf" plural pattern), silently
    dropping the subject for every Detective-token maker (Museum Nightwatch:
    "When this creature dies, create a 2/2 white and blue Detective creature
    token."). Fixed via an ``IRREGULAR_SINGULAR`` identity-mapping exception
    (the "djinn"/"efreet" precedent)."""
    assert ("token_maker", "you", "Detective") in _idents("Museum Nightwatch")


def test_token_maker_empty_types_mirror_fallback():
    """ADR-0038 W5b: phase's ``Token`` effect carries NO ``types`` at all for
    Brudiclad, Telchor Engineer's own triggered maker ("create a 2/1 blue
    Phyrexian Myr artifact creature token") — resolved via the SAME bucket-B
    ``_mirror_token_maker_type_subjects`` mirror ``type_matters``'s
    token-profile membership reconciliation already uses (ADR-0036/0037
    T10-finalize2), literal-gated on "create ... creature token(s)" so a
    non-creature (Treasure/Clue) empty-typed token never wrongly fires. A
    THIRD-person "creates?" widening on the SHARED ``_TOKEN_MAKER_PATTERN``
    was tried and REVERTED in this pass — that pattern is the SAME one
    legacy's own kept-mirror scans on every clause, so widening it widened
    legacy's OWN ground truth to opponent-directed "Its controller
    creates ..." clauses too (a corpus-wide re-measurement showed live_only
    INCREASE, not shrink). ADR-0038 W5c closes the symmetric case via a
    LOCAL, lane-only regex instead (:func:`test_token_maker_each_player_
    creates_widening`) — the shared pattern itself stays unwidened."""
    assert ("token_maker", "you", "Myr") in _idents("Brudiclad, Telchor Engineer")


def test_token_maker_excludes_token_copy_boundary():
    """CRITICAL BOUNDARY (CR 707): "create a token that's a copy of ..."
    (Rite of Replication) is ``token_copy_makers`` (a separate, already-
    PROMOTED concept — ``CopyTokenOf``/``Populate``/``BecomeCopy``), never
    ``token_maker`` — neither the structural nor the nested-descent arm
    (:func:`iter_nested_token_effects`) reads a ``Token`` tag off a
    token-COPY clause because phase never nests one there (corpus-verified).
    """
    assert "token_maker" not in _keys("Rite of Replication")


def test_token_maker_recovered_node_unconditional_mirror():
    """ADR-0038 W5c: the byte-identical kept mirror (``_detect_token_maker``)
    now runs UNCONDITIONALLY per clause, closing the recovered-node tail
    with NO OTHER structural make_token anchor on the card — a whole-clause
    Unimplemented residue (Consuming Blob's "create a green Ooze creature
    token with '...'") decorates with an EMPTY types tuple via the
    ``make_token`` recovery row, but W5b's ``need_mirror`` flag only trips
    when the SAME per-unit loop iterates at least one node, so a LONE
    empty-types node with no sibling stayed gap-only under that gate. CR
    701.7/111.2."""
    assert ("token_maker", "you", "Ooze") in _idents("Consuming Blob")


def test_token_maker_each_player_creates_widening():
    """ADR-0038 W5c: a LOCAL "each player creates" regex (CR 111.2 — you're
    one of the "each player"s, so you get a token too), scoped to
    ``_token_maker`` only — never the SHARED ``_TOKEN_MAKER_PATTERN`` W5b's
    reverted attempt widened (see :func:`test_token_maker_empty_types_
    mirror_fallback`). Catches the inflected third-person "creates"
    (Elephant Resurgence: "Each player creates a green Elephant creature
    token."). Deliberately excludes an "other than target player" qualifier
    (Death by Dragons: "Each player other than target player creates a 5/5
    red Dragon creature token with flying." — the excluded player could be
    YOU, so it is not symmetric)."""
    assert ("token_maker", "you", "Elephant") in _idents("Elephant Resurgence")
    assert "token_maker" not in _keys("Death by Dragons")
    assert ("token_copy_makers", "you", "") in _idents("Rite of Replication")


def test_token_maker_copy_populate_boundary_shed():
    """ADR-0038 W6 endgame: the 85-card copy/Populate BOUNDARY shed (CR
    707.1/111.2, Dan's clone-vs-token-copy boundary) — "create a token
    that's a copy of..." / Populate is ``token_copy_makers`` (promoted),
    never ``token_maker``, on 3 further representatives beyond the
    existing Rite of Replication pin (a corpus-wide live-vs-crosswalk
    set-diff confirms every blank-subject token_maker live_only ident on
    the corpus traces to a copy/Populate face on that same card — no
    oracle-text pattern proxy needed, the diff is exact).

    Populate is the exception: CR
    701.36a's copy is always of a creature token you control, so it also makes
    a creature token (``crosswalk.keyword_token_creations``, subject "") while
    staying ``token_copy_makers``. A copy of a nontoken creature stays out."""
    for name in ("Cackling Counterpart", "Mirror Match"):
        assert "token_maker" not in _keys(name)
        assert ("token_copy_makers", "you", "") in _idents(name)
    trostani = _idents("Trostani, Selesnya's Voice")
    assert ("token_copy_makers", "you", "") in trostani
    assert ("token_maker", "you", "") in trostani


def test_token_maker_directed_controller_grant_shed():
    """ADR-0038 W6 endgame: Soul of Emancipation's "For each of those
    permanents, its controller creates a 3/3 white Angel creature token
    with flying" is legacy's SOLE remaining genuine-looking live_only
    gap — but it is a legacy over-fire, not a real member.

    Legacy's old-IR structural arm resolves a SINGLE-target "Its
    controller creates ..." token grant correctly to the DIRECTED
    ``opp`` scope (Pongify / Beast Within / Generous Gift all resolve
    ``scope='opp'`` in old_ir_for, verified this session — CR 111.2's
    "the player who creates a token is its owner" ties the token to the
    DESTROYED PERMANENT's controller, not the caster), so those never
    open a token_maker "you" signal via the structural arm (they DO
    over-fire 'you' via a SEPARATE default-scope bug already tracked as
    cw_only, out of scope here). But for Soul of Emancipation's
    MULTI-target "for each of those [up to three destroyed permanents],
    its controller creates ..." construct, the SAME old-IR resolver
    loses the per-permanent controller reference entirely and defaults
    to scope='you' (confirmed via direct ``old_ir_for`` inspection) —
    the SAME "unset-controller defaults to you" bug pattern already
    adjudicated as a mandatory shed elsewhere in this wave
    (sacrifice_outlets' CR 109.5 unset-controller default), just
    manifesting through the multi-target for-each idiom instead of a
    bare imperative. The token genuinely goes to WHOEVER's permanent got
    destroyed (usually an opponent's, sometimes your own) — a directed
    gift, never a reliable "you" token-maker build-around — matching
    this lane's own established design boundary that a directed "its
    controller creates" grant is deliberately excluded from the "you"
    signal (see :func:`test_token_maker_each_player_creates_widening`'s
    docstring). CR 111.2/109.5."""
    assert "token_maker" not in _keys("Soul of Emancipation")


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("The Locust God", True),  # "whenever you draw a card" — Drawn trigger
        ("Orcish Bowmasters", False),  # opponent-draw punisher — not draw_matters
        ("Mulldrifter", False),  # self-ETB value, no draw trigger
    ],
)
def test_draw_matters_trigger_event(name, should_fire):
    assert (("draw_matters", "you", "") in _idents(name)) is should_fire


# ── Batch 2 (ADR-0035 Stage 2): the next 12 concepts ──────────────────────────


@pytest.mark.parametrize(
    ("name", "ident"),
    [
        ("Blood Artist", ("death_matters", "any", "")),  # Or[self, another creature]
        ("Midnight Reaper", ("death_matters", "you", "")),  # creature you control
    ],
)
def test_death_matters_fires_with_scope(name, ident):
    assert ident in _idents(name)


@pytest.mark.parametrize(
    "name",
    ["Solemn Simulacrum", "Mulldrifter"],  # bare-self death / no death trigger
)
def test_death_matters_excludes_self_and_nondeath(name):
    assert "death_matters" not in _keys(name)


@pytest.mark.parametrize(
    "name",
    [
        "Clavileño, First of the Blessed",  # "It gains" — the attacking Vampire
        "Showstopper",  # "creatures you control gain"
        "Rabid Attack",  # "target creatures you control … gain"
        "Infernal Scarring",  # "Enchanted creature … has"
        "Doom Weaver",  # a soulbond pair
        "Time Lord Regeneration",  # Time Lord, CR 205.3m's two-word creature type
    ],
)
def test_death_matters_reads_a_granted_dies_payoff(name):
    """A "When this creature dies, <payoff>" granted to a creature you control
    pays its controller each time one dies (CR 113.1a, 603.3a, 700.4): the
    granter is a death payoff."""
    assert ("death_matters", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        "Mathas, Fiend Seeker",  # granted to an opponent's creature: it pays them
        "Endless Whispers",  # every creature: each controller alike
        "Kaya the Inexorable",  # returns the dying creature to hand: resilience
        "Feign Death",  # returns it to the battlefield: dies_recursion's
        "Expedition Diviner",  # granted to itself: a self-death payoff
        "Pest Infestation",  # a token's own death trigger
    ],
)
def test_death_matters_skips_grants_that_pay_no_death(name):
    assert "death_matters" not in _keys(name)


def test_granted_trigger_resolves_its_chosen_target():
    """Clavileño's "It gains '…'" goes to the attacking Vampire its trigger
    targets: the grantee is that filter, threaded through the chain."""
    tree = _tree("Clavileño, First of the Blessed")
    [granted] = [g for u in tree.units for g in iter_granted_triggers(u)]
    assert granted.chosen
    assert filter_subtypes(granted.grantee) == ("Vampire",)


@pytest.mark.parametrize(
    "name",
    [
        "Time Warp",
        "Expropriate",  # a vote's per-choice branch
        "Stitch in Time",  # a coin flip's win branch
        # ControlNextTurn's grant_extra_turn_after: "After that turn, that player
        # takes an extra turn" (its rulings: each cast creates an extra turn,
        # CR 500.7).
        "Emrakul, the Promised End",
        # A typed ExtraTurn since phase v0.118.0 (the
        # timesifter_unbound_extra_turn ledger bridge before).
        "Timesifter",
    ],
)
def test_extra_turns_fires(name):
    assert ("extra_turns", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    ["Gray Merchant of Asphodel", "Basilisk Collar"],  # gain_life / granted lifelink
)
def test_lifegain_makers_fires(name):
    assert ("lifegain_makers", "you", "") in _idents(name)


def test_own_lifelink_keyword_fires_lifegain_makers():
    # ADR-0035 Stage-A recall (+325 corpus): the card's OWN printed lifelink
    # keyword opens lifegain_makers via the keyword path (mirrors
    # _signals_ir._IR_KEYWORD_MAP["lifelink"]) — the _lifegain_makers typed lane
    # reads only gain_life effects + GRANTED lifelink, so a vanilla-lifelink
    # creature (no grant node) needed this keyword row.
    from mtg_utils._analysis.lanes import _keyword_field_signals

    sigs = _keyword_field_signals(frozenset({"Lifelink"}), "Aerial Responder")
    assert ("lifegain_makers", "you", "") in {(s.key, s.scope, s.subject) for s in sigs}
    # a non-lifegain evergreen keyword does not open the lane
    assert not _keyword_field_signals(frozenset({"Flying"}), "Bird")


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 4 (CR 119.3) — a GainLife effect buried ANYWHERE
        # under a unit, reached via the has_nested_roll_die / has_nested_
        # flip_coin / has_nested_fight precedent (one iter_typed_nodes deep
        # walk, no per-container code): a GrantTrigger on an Aura's OWN
        # enchanted permanent (Farmstead — "Enchanted land has 'At the
        # beginning of your upkeep, you may pay {W}{W}. If you do, you gain
        # 1 life.'"), a GrantAbility activated ability on an Aura (Ephara's
        # Radiance — "Enchanted creature has '{1}{W}, {T}: You gain 3
        # life.'") or granted to EVERY permanent of a type (Victual Sliver
        # — "All Slivers have '{2}, Sacrifice this permanent: You gain 4
        # life.'"), and the SAME GrantTrigger buried a level DEEPER still
        # inside a created TOKEN's own static_abilities (Send in the Pest
        # — "create a ... Pest ... token with 'Whenever ~ attacks, you gain
        # 1 life.'").
        "Farmstead",
        "Ephara's Radiance",
        "Victual Sliver",
        "Send in the Pest",
    ],
)
def test_lifegain_makers_nested_grant_arm(name):
    assert ("lifegain_makers", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 4 (CR 119.3) — the bucket-B text-idiom bridge
        # (arms 1-3 above find NOTHING — no GainLife node anywhere): Drain
        # Life's capped-lifegain formula ("gain life equal to the damage
        # dealt, but not more life than ...") and Soul Burn's sibling both
        # phase-parse as a bare Unimplemented "gain" clause; Predator's
        # Rapport's "gain life equal to that creature's power plus its
        # toughness" the same; Necravolver's kicker-BRANCHED granted
        # trigger ("with 'Whenever ~ deals damage, you gain that much
        # life.'") fails to structure as a clean GrantTrigger because the
        # grant itself is conditional on which kicker was paid.
        "Drain Life",
        "Soul Burn",
        "Predator's Rapport",
        "Necravolver",
    ],
)
def test_lifegain_makers_text_idiom_bridge(name):
    assert ("lifegain_makers", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 4 — the text-idiom bridge's per-CLAUSE exclusion
        # (boundary lesson (iii)): "Whenever you gain life, <payoff>" is the
        # ubiquitous lifegain_MATTERS trigger CONDITION (a card that CARES
        # about gaining life, not a SOURCE of it) — phase parses the
        # WheneverEvent condition itself perfectly structurally, so this is
        # a precision gate, not a parser-gap workaround. Covers the "gain OR
        # LOSE life" variant (Wax-Wane Witness) and the "for the first time
        # each turn" variant (Deathless Knight), neither of which put a
        # comma immediately after "life" in the SAME shape as a genuine
        # source clause.
        "Ajani's Pridemate",
        "Sanguine Bond",
        "Wax-Wane Witness",
        "Deathless Knight",
    ],
)
def test_lifegain_makers_excludes_lifegain_matters_trigger_condition(name):
    assert "lifegain_makers" not in _keys(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 4 (CR 119.3) — ADJUDICATED SHEDS. Legacy's OLD
        # IR mis-projects EVERY "target opponent gains N life" / "each
        # OTHER player gains N life" effect's scope as "any" (a genuine
        # scope-derivation bug in the retired project.py pipeline, verified
        # this session via old_ir_for), so legacy's own scope in
        # ("you","any") gate incorrectly admits an OPPONENT-benefit
        # drawback/alt-cost as a lifegain SOURCE. The crosswalk reads
        # phase's ACTUAL structured player field (Typed controller=
        # "Opponent", or an "Another" player property) and correctly
        # excludes all of them — none is a genuine lifegain_makers member.
        "Fiery Justice",
        "Invigorate",
        "Phelddagrif",
        "Soldevi Steam Beast",
        "Armistice",
        "Reverent Silence",
        "Questing Phelddagrif",
        # Flames of the Blood Hand is a lifegain PREVENTION shield ("that
        # player gains no life instead"), never a source at all.
        "Flames of the Blood Hand",
    ],
)
def test_lifegain_makers_excludes_opponent_benefit_gain(name):
    assert "lifegain_makers" not in _keys(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 4 (CR 119.3) — beyond-legacy GAINS legacy misses
        # (its own gain_life scope-derivation gap, same root cause as the
        # opponent-benefit sheds above, but these targets are genuinely
        # "you"/"any"/symmetric-team benefits, not opponent-only):
        # Restorative Technique's "Target player gains 2 life" (an
        # unrestricted targeted gain — could target yourself); Explore the
        # Vastlands's "Each player gains 3 life" (symmetric team gain — you
        # gain too).
        "Restorative Technique",
        "Explore the Vastlands",
    ],
)
def test_lifegain_makers_beyond_legacy_gain(name):
    assert ("lifegain_makers", "you", "") in _idents(name)


def test_reanimator_is_creature_gated():
    # Sheoldred IS a creature returning creatures GY→battlefield.
    assert ("reanimator", "you", "") in _idents("Sheoldred, Whispering One")
    # GY→hand (Raise Dead, a spell) and exile-return (Oblivion Ring) are not.
    assert "reanimator" not in _keys("Raise Dead")
    assert "reanimator" not in _keys("Oblivion Ring")


def test_plus_one_makers_counter_kind_gated():
    assert ("plus_one_makers", "you", "") in _idents("Forgotten Ancient")
    # Throne of Geth proliferates — not a +1/+1 placement.
    assert "plus_one_makers" not in _keys("Throne of Geth")


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Fanatic of Mogis", True),  # each opponent — reaches a player
        ("Lightning Bolt", True),  # any target — reaches a player
        ("Pyroclasm", False),  # each creature — removal, not burn
        ("Flame Slash", False),  # target creature — removal
    ],
)
def test_direct_damage_player_reach(name, should_fire):
    assert (("direct_damage", "you", "") in _idents(name)) is should_fire


def test_landfall_fires():
    assert ("landfall", "you", "") in _idents("Lotus Cobra")


@pytest.mark.parametrize(
    ("name", "keys"),
    [
        # A payoff (lifegain_matters) is a lifegain card; a self-bleed engine
        # (wants_lifegain) is a carer that wants lifegain without supplying it.
        ("Archangel of Thune", {"lifegain_matters"}),  # life_gained trigger
        ("Ajani's Pridemate", {"lifegain_matters"}),  # life_gained trigger
        ("Dark Confidant", {"wants_lifegain"}),  # scaling self-loss (= mana value)
        ("Phyrexian Arena", {"wants_lifegain"}),  # upkeep draw-and-self-bleed
        ("Disciple of Perdition", {"wants_lifegain"}),  # dies + draw + lose_life
        # Both kinds on one card: "whenever you gain life" growth plus an attack
        # trigger that draws and loses life.
        ("Nazar, the Velvet Fang", {"lifegain_matters", "wants_lifegain"}),
    ],
)
def test_lifegain_matters_fires(name, keys):
    assert {
        key
        for key, scope, subject in _idents(name)
        if key in ("lifegain_matters", "wants_lifegain")
        and (scope, subject) == ("you", "")
    } == keys


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        # ADR-0036/0037 Stage 5 #60: a HIGH-life-total win-condition / static
        # payoff (:func:`has_high_life_total_payoff`) — life as a RESOURCE,
        # not just a one-time gain (CR 104.2 / 119.3).
        ("Felidar Sovereign", True),  # win-the-game upkeep threshold (>= 40)
        ("Test of Endurance", True),  # win-the-game upkeep threshold (>= 50)
        ("Divinity of Pride", True),  # static +4/+4 as long as >= 25 life
        ("Serra Ascendant", True),  # static pump/flying as long as >= 30 life
        ("Blood Baron of Vizkopa", True),  # static pump/flying, opponent gate too
        # A LOW-life ("N or less") gate is the OPPOSITE polarity — a
        # different, near-death signal, not read here.
        ("Convalescence", False),  # upkeep gain-life ONLY if <= 10 life
    ],
)
def test_lifegain_matters_high_life_total_payoff(name, should_fire):
    assert (("lifegain_matters", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Flickerwisp", True),  # exile + sibling return-to-battlefield
        ("Cloudshift", True),  # exile your creature, then return it
        ("Chrome Mox", False),  # exile-imprint, NEVER returns
        ("Path to Exile", False),  # exile removal + a DIFFERENT land's ETB
        ("Man-o'-War", False),  # bounce-to-HAND, not a flicker
        # task #86: a soulbond-granted self-blink, reachable only through
        # the granted-ability descent (GrantAbility.definition.effect =
        # ChangeZone(Exile, SelfRef); .sub_ability.effect =
        # ChangeZone(Battlefield, TrackedSet)).
        ("Deadeye Navigator", True),
        # task #86 (adjudicated FALSE-POSITIVE fix): a "dies" trigger's own
        # "exile it" (TriggeringSource — CR 700.4, already in the graveyard
        # by the time a dies trigger resolves) paired with a CAUSALLY
        # DISCONNECTED later token combat-damage trigger that MAY return
        # the exiled card — delayed reanimation, never a blink of a live
        # permanent. The granted-body descent first surfaces the
        # Battlefield leg; the leave links read the dying creature in the
        # graveyard (CR 700.4), so it stays excluded.
        ("Timothar, Baron of Bats", False),
    ],
)
def test_blink_flicker_sibling_return(name, should_fire):
    assert (("blink_flicker", "you", "enabler") in _idents(name)) is should_fire


def test_blink_flicker_maker_signal_is_always_high_confidence():
    """The MAKER lane (:func:`_blink_flicker`) only ever emits HIGH — the
    task #83 blink preset view's discriminator (:func:`blink_flicker_is_maker`)
    depends on this."""
    from mtg_utils._analysis.lanes import blink_flicker_is_maker

    sigs = [
        s
        for s in extract_crosswalk_signals(_tree("Flickerwisp"))
        if s.key == "blink_flicker"
    ]
    assert sigs
    assert all(s.confidence == "high" for s in sigs)
    assert all(blink_flicker_is_maker(s) for s in sigs)


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Intangible Virtue", True),  # YOUR token anthem
        ("Anointer Priest", True),  # YOUR-token ETB trigger
        # YOUR-token leaves-the-battlefield trigger (CR 603.6c)
        ("Zurgo Stormrender", True),
        ("Virulent Plague", False),  # symmetric -2/-2 token hoser
    ],
)
def test_tokens_matter_token_predicate(name, should_fire):
    assert (("tokens_matter", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Sol Ring", True),  # nonland, makes 2 — acceleration
        ("Command Tower", True),  # land, any-identity — fixing
        ("Llanowar Elves", True),  # nonland dork — acceleration
        ("Forest", False),  # basic land single-color tap — the mana base
    ],
)
def test_ramp_land_base_vs_accel_fixing(name, should_fire):
    assert (("ramp", "you", "") in _idents(name)) is should_fire


# ADR-0038 W3 batch 4 (lands-and-ramp cluster): the GRANTED mana ability
# descent (mechanism (b) — a GrantAbility.definition precedent). Verified CR:
# 106.1 (mana), 605.1a (mana ability definition), 305 (land base split).
@pytest.mark.parametrize(
    "name",
    [
        "Joiner Adept",  # "Lands you control have '{T}: Add one mana of any
        # color.'" — LAND recipient, FIXING (any color) -> fire
        "Citanul Hierophants",  # "Creatures you control have '{T}: Add {G}.'"
        # — nonland recipient -> fire unconditionally
        "Awakening Zone",  # a CREATED TOKEN's own nested granted mana ability
        # ("It has 'Sacrifice this token: Add {C}.'")
    ],
)
def test_ramp_granted_mana_ability_descent(name):
    assert ("ramp", "you", "") in _idents(name)


# ── ADR-0039 W7: ramp landfall promotion (structural closers + 2 ledgered
#    bridges, PROMOTED — live_only 0) ───────────────────────────────────────


def test_ramp_granted_trigger_mana_body():
    """Mark of Sakiko: "Enchanted creature has 'Whenever ~ deals combat
    damage to a player, add that much {G}...'" — a granted TRIGGERED mana
    body (``GrantTrigger``, not ``GrantAbility``), read via
    :func:`granted_mana_defs`'s widened modification-tag check."""
    assert ("ramp", "you", "") in _idents("Mark of Sakiko")


def test_ramp_granted_ability_relaxed_mana_gate():
    """Bigger on the Inside: "Target player adds two mana of any one
    color..." fails CR 605.1a's own no-target clause (so ``is_mana_ability``
    is unset) but still structurally produces mana — the relaxed OR gate
    reads the definition's own effect tag instead."""
    assert ("ramp", "you", "") in _idents("Bigger on the Inside")


def test_ramp_returnasaura_granted_mana():
    """Harold and Bob, First Numens: "It's an Aura enchantment with enchant
    Forest you control and 'Enchanted Forest has "{T}: Add three mana of
    any one color..."'" — a mana ability granted via ``ReturnAsAura``'s own
    ``grants`` list, a tree position :func:`iter_static_defs`'s narrow
    field walk never reaches."""
    assert ("ramp", "you", "") in _idents("Harold and Bob, First Numens")


@pytest.mark.parametrize(
    "name",
    [
        "Minimus Containment",  # "Enchanted permanent is a Treasure artifact …"
        "Vraska, Betrayal's Sting",  # -2: "Target creature becomes a Treasure …"
        "Kitesail Larcenist",  # each player's chosen target becomes a Treasure
    ],
)
def test_a_treasure_conversion_of_an_answered_permanent_is_not_ramp(name):
    """ "… becomes a Treasure artifact with '{T}, Sacrifice this artifact: Add
    one mana of any color' and loses all other abilities" answers the enchanted
    or targeted permanent, which keeps its controller (CR 110.2; a change of
    control is a layer-2 effect, 613.1b, and this one changes types), so that
    player, usually an opponent, sacrifices it for mana (CR 602.2).
    No ramp of yours (``board_and_ramp._neutralizes_one_object``)."""
    assert ("ramp", "you", "") not in _idents(name)


def test_ramp_granted_sacrifice_cost_is_acceleration():
    """Rain of Filth: "lands you control gain 'Sacrifice ~: Add {B}.'" is a
    single, non-fixing {B} grant — basic-equivalent by the bare accel/
    fixing gate — but the grant's OWN cost is a Sacrifice, not the land's
    existing {T}: a BONUS mana source layered on top of the land's own tap
    ability, never the land's "mana base" identity (CR 106.1/605.1a)."""
    assert ("ramp", "you", "") in _idents("Rain of Filth")


def test_ramp_grant_unimplemented_body_synthesis():
    """The former ``ramp_grant_unimplemented_body`` ledgered bridge,
    RETIRED (ADR-0039 task #82) into ``tree_synthesis._arm_ramp_grant_
    unimplemented_body``: Katilda / Tazri's self-referential "add one mana
    of any of ~'s colors" and Old-Growth Troll's compound two-quoted-
    granted-ability body both park the WHOLE granted ability as
    Unimplemented — the synthesized "ramp" node reads through ``_ramp``'s
    OWN typed ``effect_concepts("ramp")`` walk, no lane code at all."""
    for name in (
        "Katilda, Dawnhart Prime",
        "Old-Growth Troll",
        "Tazri, Stalwart Survivor",
    ):
        assert ("ramp", "you", "") in _idents(name)


def test_ramp_dropped_add_mana_clause_synthesis():
    """The former ``ramp_dropped_add_mana_clause`` ledgered bridge's
    22-of-24-name graduation (ADR-0039 task #82) into ``tree_synthesis.
    _arm_ramp_dropped_add_mana_clause`` — a per-``Unimplemented``-node "add
    {mana-expression}" read (scaling/restricted/note-type/die-roll
    residue), never a whole-card regex."""
    for name in (
        "Neheb, the Eternal",
        "Squandered Resources",
        "Rasputin, the Oneiromancer",
        '"Name Sticker" Goblin',
    ):
        assert ("ramp", "you", "") in _idents(name)


def test_ramp_dropped_add_mana_clause_bridge_narrowed():
    """The 1 name left in the NARROWED ``ramp_dropped_add_mana_clause``
    bridge — genuinely un-synthesizable by any current arm. Raggadragga,
    Goreguts Boss is a mana-ability-HAVER support card (no add-mana clause
    of its own at all; its ``keywords`` list is empty)."""
    assert ("ramp", "you", "") in _idents("Raggadragga, Goreguts Boss")


def test_keyword_effect_unit_origin_braid_of_fire():
    """Braid of Fire's Cumulative Upkeep "Add {R}" structures off the
    phase record's ``keywords`` field (an ``EffectCost``-tagged variant
    whose ``effect`` is the payoff body) — a tree position ``abilities``/
    ``triggers``/``static_abilities``/``replacements`` never reads at
    all, so the card previously carried ZERO ability units for any arm to
    ever reach. ``_keyword_effect_units`` (task #87) closes the gap: the
    card now carries exactly one ``"keyword"``-origin ``AbilityUnit``
    whose decorated effect is the REAL ``ramp`` concept — graduating the
    former ``ramp_dropped_add_mana_clause`` bridge row a SECOND time (see
    ``test_ramp_dropped_add_mana_clause_bridge_narrowed`` — Braid of Fire
    no longer needs it at all)."""
    tree = _tree("Braid of Fire")
    kw_units = [u for u in tree.units if u.origin == "keyword"]
    assert len(kw_units) == 1
    assert kw_units[0].kind == "Mana"
    assert [c.concept for c in kw_units[0].effects] == ["ramp"]
    assert ("ramp", "you", "") in _idents("Braid of Fire")

    from mtg_utils._analysis.bridge_ledger import bridge_fires

    assert bridge_fires("ramp_dropped_add_mana_clause", tree) is False


@pytest.mark.parametrize(
    ("name", "kind", "concept"),
    [
        ("Aboroth", "PutCounter", "place_counter"),
        ("Braid of Fire", "Mana", "ramp"),
        ("Infernal Darkness", "PayCost", OTHER),
        ("Karplusan Minotaur", "FlipCoins", "flip_coin"),
        ("Psychic Vortex", "Draw", "draw"),
        ("Sheltering Ancient", "PutCounter", "place_counter"),
    ],
)
def test_keyword_effect_unit_origin_corpus_census(name, kind, concept):
    """v0.23.0's full ``EffectCost``-keyword census (task #87, corpus
    swept): exactly 9 commander-legal cards, all ``CumulativeUpkeep``.
    Every one of them now carries a ``"keyword"``-origin unit (no arm
    ever silently drops one); only Braid of Fire's ``Mana`` tag maps to a
    ported concept today — the rest decorate as ``other`` (a real,
    lossless tail, not a silent drop) until a future batch ports their own
    effect tags (Aboroth/Sheltering Ancient: PutCounter; Herald of
    Leshrac: GainControl; Infernal Darkness: PayCost; Jötun Grunt:
    PutAtLibraryPosition; Karplusan Minotaur: FlipCoin; Psychic Vortex:
    Draw; Varchild's War-Riders: Token)."""
    tree = _tree(name)
    kw_units = [u for u in tree.units if u.origin == "keyword"]
    assert len(kw_units) == 1, name
    assert kw_units[0].kind == kind, name
    assert [c.concept for c in kw_units[0].effects] == [concept], name


def test_keyword_effect_unit_secondary_gains_adjudicated():
    """Two SECONDARY genuine gains the new origin's general per-unit reads
    independently produce (task #87, corpus-diff adjudicated, documented
    in ``bridge_ledger._RAMP_DROPPED_NAMES``'s own comment — neither is a
    ``ramp`` concern, both are the general per-unit machinery finally
    reaching a unit it could never see before):

    Jötun Grunt's Cumulative Upkeep body ("Put two cards from a single
    graveyard on the bottom of their owner's library") targets an unowned
    "a single graveyard" filter (no ``Owned``/``controller`` field at
    all) — ``_graveyard_matters``'s per-effect InZone-Graveyard arm
    defaults it to scope "you" (CR 400.7), the SAME no-owner-field default
    the lane already applies to every other effect shape.

    Varchild's War-Riders' Cumulative Upkeep body creates a genuine
    creature-type token (a 1/1 red Survivor) — ``_type_matters_go_wide``'s
    token-maker arm (ii) now sees it, opening the card's OWN ``Warrior``
    CLASS_TRIBE at low confidence, the same reconciliation Kalitas/Daxos
    already get."""
    assert ("graveyard_matters", "you", "") in _idents("Jötun Grunt")
    assert ("type_matters", "you", "Warrior") in _idents("Varchild's War-Riders")


# ── Batch-2 over-fire regressions (rules-lawyer adjudicated; ADR-0035) ─────────
# The systemic root: phase's ``{Non: X}`` negation wrapper was flattened to its
# POSITIVE inner type word, so a "nonland permanent" satisfied ``"Land" in subject``
# and a "noncreature" satisfied ``"Creature" in subject``. The fix drops the Non
# wrapper (CR 207.2c / 400.7); these pin the four adjudicated over-fires gone while
# the legitimate positive reads survive.


@pytest.mark.parametrize(
    "name",
    ["Brainstealer Dragon", "Builder's Talent"],  # "a nonland permanent enters"
)
def test_landfall_not_fired_by_nonland_permanent(name):
    """A ``{Non: Land}`` "nonland permanent" enters-trigger must NOT read as
    landfall — the negation is dropped, never flattened to a positive ``Land``."""
    assert "landfall" not in _keys(name)


def test_real_landfall_still_fires_after_non_fix():
    """A genuine "a land enters" trigger (positive ``Land``) is unaffected."""
    assert ("landfall", "you", "") in _idents("Lotus Cobra")


# ── ADR-0038 W3 batch 4 (lands-and-ramp cluster): landfall's enabler tail ──────
# Verified CR: 207.2c (landfall ability word), 305.1/305.2/305.4 (land-play
# rules), 400.7 (zone-change identity), 603.6a (enters-the-battlefield trigger).


@pytest.mark.parametrize(
    "name",
    [
        "Searing Blaze",  # "Landfall — if you had a land enter ... this turn"
        "Crucible of Worlds",  # GraveyardCastPermission mode, affected=Land
        "Exploration",  # MayPlayAdditionalLand static mode
        "Gysahl Greens",  # created token's OWN nested land-ETB GrantTrigger
        "Splendid Reclamation",  # change_zone Graveyard->Battlefield, Land subject
    ],
)
def test_landfall_enabler_tail_structural_arms(name):
    assert ("landfall", "you", "") in _idents(name)


def test_landfall_excludes_colon_bridged_shed():
    """Tameshi, Reality Architect: "Return a land you control to its owner's
    hand: Return target artifact or enchantment card ... from your graveyard
    to the battlefield" — the land BOUNCES to hand as an activation cost; the
    graveyard->battlefield return targets only artifact/enchantment, never
    land (CR 305.1). An adjudicated legacy over-fire (the old regex's
    colon-bridge), not a genuine landfall enabler."""
    assert "landfall" not in _keys("Tameshi, Reality Architect")


def test_reanimator_not_fired_by_noncreature_return():
    """Astelli Reclaimer returns a "noncreature, nonland permanent" card from the
    graveyard — the ``{Non: Creature}`` must not satisfy the is-creature gate."""
    assert "reanimator" not in _keys("Astelli Reclaimer")


# ── sacrifice_outlets: the label over the derived links (ADR-0070) ──────────
# ``links.labels.makes_you_sacrifice``: a sacrifice (CR 701.21a) of another
# permanent of yours, not only tokens the card made, not lands alone. The
# strict reading of the card's own text: forced, keyword and handed-out
# sacrifices are all in (Dan's decision, 2026-11-28).
_OUTLET = ("sacrifice_outlets", "you", "")
_PAYOFF = ("sacrifice_payoffs", "you", "")


@pytest.mark.parametrize(
    "name",
    [
        "Grave Pact",  # "each opponent sacrifices": an edict
        "Dictate of Erebos",
        "Sheoldred's Edict",  # a modal "each opponent sacrifices" charm
        "Tomb Blade",  # "unless that player sacrifices": the target's choice
        "Witch-king, Bringer of Ruin",  # "defending player sacrifices"
        "Labyrinth Raptor",
        "Nicol Bolas, Planeswalker",  # "that player … then sacrifices"
        "Undercity Plague",
        "Liliana of the Veil",  # -6: target player's piles
        "Michiko Konda, Truth Seeker",  # a source an opponent controls
    ],
)
def test_another_players_sacrifice_is_no_outlet(name):
    """A sacrifice another player makes is an edict, not an outlet: a player
    sacrifices only a permanent they control (CR 701.21a)."""
    assert _OUTLET not in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        "Funeral March",  # "its controller sacrifices a creature of their choice"
        "Tainted Aether",  # "a creature enters, its controller sacrifices"
        "Phyrexian Obliterator",  # "that source's controller sacrifices"
        "Fade Away",  # "for each creature, its controller sacrifices"
        "Maarika, Brutal Gladiator",  # "that creature's controller sacrifices"
        "Strangling Grasp",  # the enchanted permanent's controller
    ],
)
def test_a_sacrifice_either_player_makes_is_no_outlet(name):
    """ "Its controller sacrifices" over an object either player can control is
    a sacrifice of either side's (``whose == "either"``): it stays with the
    edicts, and is no outlet. The old lane read these as yours (its W7
    ``ParentTargetController`` split); the label reads the rules."""
    assert _OUTLET not in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        "Ashnod's Altar",  # an activation cost
        "Siege-Gang Commander",  # "{1}{R}, Sacrifice a Goblin:"
        "Vampiric Rites",
        "Boilerbilges Ripper",  # "another creature or enchantment"
        "Hardened Tactician",  # "Sacrifice a token: Draw a card."
        "Rat King, Pale Piper",
        "Chitterspitter",  # "you may sacrifice a token" (an upkeep trigger)
        "Disciple of Bolas",  # "sacrifice another creature" as it enters
        "Lunarch Mantle",  # "Sacrifice a permanent:" in the ability it hands out
        "Goremand",  # "As an additional cost to cast this spell" (CR 601.2f)
        "Salvage Titan",  # an alternative cost (CR 118.9)
        "Flare of Fortitude",
        "Delraich",
        "Dread Return",  # "Flashback—Sacrifice three creatures." (CR 702.34a)
        "Cabal Therapy",
        "Gift of Doom",  # "Morph—Sacrifice another creature."
        "Mycoloth",  # devour (CR 702.82a)
        "Thromok the Insatiable",  # a devour phase leaves unparsed
        "Dragon Broodmother",  # devour on a token it makes
        "Dracoplasm",  # "As this creature enters, sacrifice any number"
        "Silumgar Scavenger",  # exploit (CR 702.110a)
        "Light 'Em Up",  # casualty (CR 702.153a)
        "High Fae Negotiator",  # bargain (CR 702.166a)
        "Anhelo, the Painter",  # casualty handed to your spells
        "Silverquill, the Disputant",
        "Ob Nixilis of the Black Oath",  # the emblem's "Sacrifice a creature:"
    ],
)
def test_a_sacrifice_of_yours_is_an_outlet(name):
    assert _OUTLET in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        # "At the beginning of your upkeep, sacrifice a creature other than this
        # creature": the old lane called it a drawback; the strict reading
        # counts it (the impact number weighs it).
        "Lord of the Pit",
        # "When this Aura leaves the battlefield, sacrifice enchanted
        # creature": a creature you control (CR 701.21a).
        "Last Voyage of the _____",
    ],
)
def test_a_sacrifice_forced_on_you_is_an_outlet(name):
    assert _OUTLET in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        "Tectonic Split",  # "sacrifice half the lands you control"
        "Infernal Denizen",  # "sacrifice two Swamps"
        "Akuta, Born of Ash",  # "sacrifice a Swamp"
    ],
)
def test_a_land_sacrifice_is_no_outlet(name):
    """Lands alone are ``land_sacrifice_makers``' (the label's own decision,
    CR 205.3i's land subtypes naming lands)."""
    assert _OUTLET not in _idents(name)


def test_a_ward_cost_is_no_outlet():
    """Mishra, Tamer of Mak Fawa's "Ward—Sacrifice a permanent" is paid by the
    player who targets (CR 702.21a)."""
    assert _OUTLET not in _idents("Mishra, Tamer of Mak Fawa")


@pytest.mark.parametrize(
    ("name", "outlet", "payoff"),
    [
        ("Ashnod's Altar", True, False),  # the outlet
        # "Whenever a player sacrifices a creature": a payoff yours set off
        ("Mortician Beetle", False, True),
        # both: an upkeep sacrifice and "Whenever you sacrifice a creature"
        ("Smothering Abomination", True, True),
        ("Diabolic Edict", False, False),  # an edict
        # "Whenever an opponent sacrifices a creature": an edict payoff
        ("Malik, Grim Manipulator", False, False),
    ],
)
def test_sacrifice_outlets_and_payoffs_split(name, outlet, payoff):
    """The one mixed key split on 2026-11-28: a card that makes you sacrifice
    is an outlet, a trigger waiting for your sacrifice a payoff
    (``links.labels.pays_off_your_sacrifice``)."""
    idents = _idents(name)
    assert (_OUTLET in idents, _PAYOFF in idents) == (outlet, payoff)


def test_death_matters_not_fired_by_noncreature_arrival():
    """Scrapheap watches an artifact/enchantment put into the graveyard from the
    battlefield — only CREATURES "die" (CR 700.4), so it must not fire."""
    assert "death_matters" not in _keys("Scrapheap")


@pytest.mark.parametrize(
    "name",
    ["Kithkin Mourncaller", "Rakish Crew"],  # creature-subtype dies payoffs
)
def test_death_matters_creature_subtype_preserved(name):
    """A dies-trigger watching creature subtypes — Kithkin/Elf, and an ``AnyOf`` of
    Assassin/Mercenary/Pirate/Rogue/Warlock — is a real creature-death payoff that
    must survive the CR-700.4 creature gate."""
    assert "death_matters" in _keys(name)


def test_filter_type_words_drops_non_negation():
    """``{Non: Land}`` is DROPPED (not flattened to ``Land``) — the systemic root of
    the landfall / reanimator over-fires (CR 207.2c / 400.7)."""
    from mtg_utils._card_ir.crosswalk import trigger_subject

    bsd = _tree("Brainstealer Dragon")
    enters = next(u for u in bsd.units if u.trigger_event == "enters")
    subj = trigger_subject(enters.node)
    assert "Land" not in subj  # the "nonland" arm must not surface Land
    assert "Permanent" in subj  # the positive "Permanent" word survives


def test_filter_type_words_recurses_anyof():
    """An ``{AnyOf: [{Subtype: Assassin}, …]}`` disjunction surfaces its inner
    subtypes (parallel to the Or/And recursion) — Rakish Crew's creature set."""
    from mtg_utils._card_ir.crosswalk import trigger_subject

    rc = _tree("Rakish Crew")
    dies = next(u for u in rc.units if u.trigger_event == "dies")
    subj = trigger_subject(dies.node)
    assert "Assassin" in subj
    assert "Mercenary" in subj


# ── Batch 3 (ADR-0035 Stage 2): big over-fire lanes + doer cluster ────────────


def test_batch3_framework_filter_helpers():
    """The new typed filter reads: core-vs-subtype split, controller, count operand."""
    from mtg_utils._card_ir.crosswalk import (
        count_operand_filter,
        effect_filter,
        filter_controller,
        filter_core_types,
        filter_subtypes,
    )

    # Stoneforge's tutor filter names the Equipment SUBTYPE, not a core type.
    sm = _tree("Stoneforge Mystic")
    tut = next(c for c in sm.effect_concepts("tutor"))
    f = effect_filter(tut.node)
    assert "Equipment" in filter_subtypes(f)
    assert "Equipment" not in filter_core_types(f)
    # Padeem's anthem affected filter is a generic own-board Artifact set.
    pad = _tree("Padeem, Consul of Innovation")
    static = next(u for u in pad.units if u.origin == "static")
    aff = static.node.affected
    assert "Artifact" in filter_core_types(aff)
    assert not filter_subtypes(aff)
    assert filter_controller(aff) == "You"
    # Inspiring Call's draw counts creatures-you-control with a +1/+1 counter.
    ic = _tree("Inspiring Call")
    draw = next(c for c in ic.effect_concepts("draw"))
    cf = count_operand_filter(draw.node)
    assert cf is not None
    assert filter_controller(cf) == "You"


def test_counter_pred_kinds_reads_typed_counters_predicate():
    """``counter_pred_kinds`` surfaces the P1P1 kind off a typed Counters predicate."""
    from mtg_utils._card_ir.crosswalk import (
        count_operand_filter,
        counter_pred_kinds,
    )

    ic = _tree("Inspiring Call")
    draw = next(c for c in ic.effect_concepts("draw"))
    assert "P1P1" in counter_pred_kinds(count_operand_filter(draw.node))


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Glorious Anthem", True),  # generic creatures-you-control anthem
        ("Inspiring Call", True),  # count operand over your creatures
        ("Goblin King", False),  # SUBTYPE anthem — type_matters, not this
    ],
)
def test_creatures_matter_generic_gate(name, should_fire):
    assert (("creatures_matter", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        # ADR-0038 W4 giant-key batch: team-anthem arm widened from
        # static-origin-only ``unit.statics`` to a whole-unit
        # ``iter_static_defs`` descent, so a ONE-SHOT GenericEffect-nested
        # (Overrun) or CreateEmblem-nested (Capitoline Triad) static def
        # fires the SAME arm as a permanent static-origin anthem — CR
        # 611.2c (the resolving effect's affected set is fixed when it
        # begins), 613.4c layer 7c.
        ("Overrun", True),  # GenericEffect-nested AddPower/AddToughness
        ("The Capitoline Triad", True),  # CreateEmblem-nested SetPower/SetToughness
        # A scaling continuous anthem (AddDynamicPower/AddDynamicToughness,
        # not the fixed Add* pair) rides the same static-def arm — CR 107.3.
        ("Call for Unity", True),
        # GrantAbility/GrantTrigger — granting a whole new ability is the
        # same team-payoff shape as granting a bare keyword (CR 113.10).
        ("Lightning Volley", True),
        # A plain top-level PumpAll role=effect (no nested static def at
        # all — the whole effect IS the modification) over the generic
        # filter — CR 611.2c/613.4c.
        ("Warrior's Honor", True),
        ("Fortify", True),
        # A scaling Pump/PumpAll whose magnitude rides ``power``/
        # ``toughness`` (not ``amount``/``count``/``value``) — CR 107.3.
        ("Might of the Masses", True),
        # A Multiply-scaled count operand (2x life for each creature) —
        # CR 107.3.
        ("Peach Garden Oath", True),
        # A Mana effect's count nested one level deeper on ``produced`` —
        # CR 107.3.
        ("Circle of Dreams Druid", True),
        # SHEDS — corpus-adjudicated, deliberately NOT ported this batch:
        # the LOW regex floor (any creature-token maker) is a bare mention
        # count, not a structural cares-about read (Siege-Gang Commander).
        ("Siege-Gang Commander", False),
        # A SUBTYPE-restricted anthem (Dragon-only) fails the no-subtype
        # gate — type_matters territory, not this lane (CR 604.1 scopes a
        # static ability's own wording; "Other Dragon creatures" names a
        # subtype, not the generic population).
        ("Karrthus, Tyrant of Jund", False),
        # A SYMMETRIC "on the battlefield" count (any controller) fails the
        # "You" controller gate — a genuinely broader population than
        # "creatures you control" (ADR-0038 boundary lesson (ii)).
        ("Blasphemous Act", False),
        # A "creatures BLOCKING it" count (Rampage) — a different subject
        # entirely, not "creatures you control".
        ("Craw Giant", False),
    ],
)
def test_creatures_matter_w4_giant_batch(name, should_fire):
    assert (("creatures_matter", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        # ADR-0038 W5 tails: mass untap ("untap all creatures you control")
        # is a board-wide pseudo-vigilance payoff, the same team-payoff
        # shape as an anthem — CR 701.26/701.26b.
        ("Vitalize", True),  # top-level ability, no trigger wrapper
        ("Aurelia, the Warleader", True),  # attack-trigger-nested
        # "untap ALL OTHER creatures you control" — the ``Another`` filter
        # property lives outside type_filters/subtypes, so it doesn't
        # perturb the generic-filter gate.
        ("Combat Celebrant", True),
        # A SINGLE-target untap-as-cost ("untap A tapped creature you
        # control") is scope='Single', not 'All' — never reaches the mass
        # gate, stays a utility cost, not a go-wide payoff.
        ("Halo Fountain", False),
        # The DYNAMIC base-P/T-set pair (SetPowerDynamic/SetToughnessDynamic
        # — "creatures you control have base power and toughness X/X") rides
        # the SAME team-anthem arm as the fixed Set*/Add* pairs — CR 613.4b.
        ("Biomass Mutation", True),
        ("Mirror Entity", True),
    ],
)
def test_creatures_matter_w5_tails_batch(name, should_fire):
    assert (("creatures_matter", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        # ADR-0038 W6 endgame: an ``Aggregate`` (Max Power) count operand —
        # "X is the greatest power among creatures you control" — reads the
        # exact GENERIC population a summed count operand does, via a
        # max/min reduction instead of a sum (CR 107.3 computed value; CR
        # 208.1 power characteristic).
        ("Monstrous Onslaught", True),  # DealDamage amount
        ("Rishkar's Expertise", True),  # Draw count
        ("Essence Harvest", True),  # GainLife/LoseLife amount
        ("Peema Aether-Seer", True),  # GainEnergy amount
        # A self-referential base-power CDA ("~'s power is equal to the
        # greatest mana value among creatures you control" — a
        # SetDynamicPower STATIC modification, role=="static") reads the
        # SAME generic-filter Aggregate shape but computes the permanent's
        # OWN characteristic (CR 613.4b), not a payoff distributed to the
        # team — the role=="effect" gate excludes it, mirroring the
        # team-anthem arm's own self-referential-CDA exclusion.
        ("Towering Gibbon", False),
        # SHEDS — corpus-adjudicated, deliberately NOT ported (the same LOW
        # regex floor / different-subject classes W4/W5 already
        # established, re-pinned here with fresh representatives):
        # a "creatures ATTACKING you" count (Blessed Reversal) is a
        # different subject, not "creatures you control" — same boundary as
        # Craw Giant's blocking count.
        ("Blessed Reversal", False),
        # Devour's sacrifice count (CR 702.82a/614.1c: "you may sacrifice
        # any number of creatures" feeding an ETB counter placement) is
        # grouped with the LOW regex floor, not a structural "creatures you
        # control" cares-about read — the sacrificed creatures are a
        # DIFFERENT (self-consuming) population, not the board.
        ("Bloodspore Thrinax", False),
    ],
)
def test_creatures_matter_w6_endgame_batch(name, should_fire):
    assert (("creatures_matter", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        # ADR-0039 W7 BRIDGES wave — the CONDITION-gate arbitrary-payoff
        # arm (:func:`_creatures_matter_condition_filter`): an existence/
        # threshold Condition wrapping an otherwise UNRELATED effect
        # over the generic creature-you-control population — CR 603.4.
        ("Chronicler of Heroes", True),  # QuantityCheck, +1/+1-counter gate
        ("Temur Battle Rage", True),  # Ferocious IsPresent, power 4+ gate
        ("Epic Struggle", True),  # QuantityComparison, "20 or more creatures"
        # EXCLUDED — a cost-reduction's OWN condition (CR 601.2f) is a
        # narrower, different care than a go-wide creature payoff, not a
        # genuine creatures_matter member (the W6 boundary worry this arm
        # was built to resolve — static_mode_tag == "ModifyCost" guard).
        ("Avatar of Might", False),
        # EXCLUDED — Kathril's condition names creatures IN YOUR
        # GRAVEYARD ("a creature card in your graveyard has flying"), not
        # the battlefield population (CR 400.2 zone distinction).
        ("Kathril, Aspect Warper", False),
        # EXCLUDED — a Soulbond ETB "pair with another UNPAIRED creature"
        # condition (CR 702.95b) is keyword-mechanic bookkeeping for ONE
        # specific pairing partner, not a population-scale care.
        ("Nearheath Pilgrim", False),
        # ADR-0039 W7: a team EVASION/UNTAP-PERMISSION static-ability
        # MODE (no modifications-list entry at all — see
        # :data:`_CREATURES_MATTER_EVASION_MODES`'s own docstring), the
        # SAME team-payoff shape as an anthem — CR 113.12 / 502 / 611.1.
        ("Keeper of Keys", True),  # CantBeBlocked, "this turn"
        ("Drumbellower", True),  # UntapsDuringEachOtherPlayersUntapStep
        ("Dread Charge", True),  # CantBeBlockedExceptBy, color-restricted
        # ADR-0039 W7: the deep static-def descent
        # (:func:`_iter_creatures_matter_static_defs`) reaches a team
        # anthem buried inside a modification's OWN granted trigger/
        # ability body (``modifications``/``definition``/``trigger``
        # fields — a shallower :func:`iter_static_defs` walk never
        # follows these) plus two widened mod tags (AddChosenKeyword,
        # GrantStaticAbility) — CR 113.10.
        ("Centaur Chieftain", True),  # Threshold-granted trigger's own pump
        ("Angelic Skirmisher", True),  # AddChosenKeyword
        ("Garruk, Savage Herald", True),  # GrantStaticAbility
        # EXCLUDED — Haunted One's granted payoff is "other creatures you
        # control that SHARE A CREATURE TYPE with it" — a TRIBAL
        # restriction phase encodes as a ``SharesQuality`` predicate, not
        # a ``Subtype`` type_filters entry, so it fails the generic gate
        # (CR 205.3, type_matters territory, not creatures_matter).
        ("Haunted One", False),
        # EXCLUDED — the granted MustAttack static lives on a TOKEN
        # GIVEN TO AN OPPONENT ("each opponent creates a ... token with
        # 'Creatures you control attack each combat if able'") — the
        # filter's "You" resolves to the token's controller (the
        # OPPONENT), not this card's own controller, so this is an
        # opponent-aggro punisher, not a "my creatures matter" signal.
        ("Goblin Spymaster", False),
        # ADR-0039 W7: the created-TOKEN's scaling power/toughness site
        # (:func:`_pump_scaling_creature_filter` widened to accept an
        # ``Aggregate`` qty, the token-creation sibling of Might of the
        # Masses' Pump-scaling site) — CR 208.1.
        ("Miming Slime", True),  # X/X token, X = greatest power
        # EXCLUDED — a self-referential named-copy CDA ("power and
        # toughness are each equal to the number of creatures named
        # Relentless Rats") computes the permanent's OWN characteristic
        # (CR 613.4b / 604.3), the same exclusion Towering Gibbon already
        # establishes for the Aggregate count-operand arm — a specific
        # named-card synergy, not a generic population care.
        ("Relentless Rats", False),
        # EXCLUDED — "each artifact creature card in your GRAVEYARD has
        # encore" is a graveyard-recursion care (CR 400.2), not a
        # battlefield population — the same InZone guard that excludes
        # Kathril's condition also excludes a static-def's ``affected``.
        ("Wire Surgeons", False),
    ],
)
def test_creatures_matter_w7_bridges_batch(name, should_fire):
    assert (("creatures_matter", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        # ADR-0039 W8 reclassification (creatures_matter RECLASSIFY +
        # ADJUDICATE ONLY — no new arm this session; see
        # /Users/danblanchard/.claude/jobs/097c2256/tmp/
        # w8_creatures_reclass/family_map.json for the full residual
        # decomposition). A full :func:`iter_typed_nodes` corpus re-walk
        # (no curated field list) over the whole live_only=2404 set
        # confirmed these SHEDS are wider corpus classes than their W4-W7
        # single-representative pins showed — reinforcing pins, same
        # gates, no code change:
        #
        # a SUBTYPE-restricted "have" grant (Sliver-lord template) —
        # the SAME shape as Karrthus's "Other Dragon creatures you
        # control have haste" (CR 205.3, type_matters territory); a
        # corpus scan found ~40 more Sliver-lord-class cards riding this
        # exact idiom in the residual alone.
        ("Capricious Sliver", False),
        # a graveyard-population Aggregate (Max Power) feeding a
        # self-referential dynamic P/T (CR 400.2 — graveyard is a
        # different public zone than the battlefield "creatures you
        # control" default population) — the SAME InZone guard that
        # excludes Wire Surgeons' graveyard-recursion static.
        ("Carrion Grub", False),
        # a single/multi-TARGET keyword grant ("target creature YOU
        # control gains indestructible" / kicked "any number of target
        # creatures you control") — CR 115.1: a spell TARGET is a
        # preselected object, not a population filter read off
        # amount/count/value/affected; this is voltron/keyword_grant_
        # target territory (a removal-adjacent protection spell), not a
        # go-wide payoff, even though the controller reads "You" (the
        # existing docstring's "single-target removal/buff (controller
        # ANY)" note undersold this — a You-scoped single/multi-target
        # grant fails the SAME way, for a different reason: TARGET
        # context, not population context).
        ("Divine Resilience", False),
    ],
)
def test_creatures_matter_w8_reclass_batch(name, should_fire):
    assert (("creatures_matter", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        # ADR-0039 W8 closer — the four family arms from the reclassifier's
        # family map (salvaged from the cut-off closer session, landed with
        # a fresh corpus measure: 2404 -> 2373 live_only, +127 adjudicated
        # beyond-legacy cw_only gains).
        #
        # DoublePTAll mass P/T multiplier over the generic team (CR 107.3 /
        # 613.4c) — the multiplier spelling of the PumpAll shape.
        ("Unnatural Growth", True),
        ("God-Eternal Rhonas", True),
        # PutCounterAll mass counter grant (CR 121.1/122.1); counter kind
        # deliberately unrestricted — a flying-counter team grant is the
        # same go-wide payoff as a +1/+1 one.
        ("Ajani Goldmane", True),
        ("Song of Eärendil", True),
        # Count operand behind an unread field wrapper (CR 107.3):
        # UpTo.max (Harvest Season, Tapped-predicate population) and
        # amount_dynamic (Shield of the Avatar's damage prevention).
        ("Harvest Season", True),
        ("Shield of the Avatar", True),
        # Or-wrapped team-anthem affected filter (CR 604.3 — Silkguard's
        # "Auras, Equipment, and modified creatures you control"), plus the
        # AddChosenSubtype mod tag (Rukarumel's chosen-type team grant,
        # CR 613.4d layer 4).
        ("Silkguard", True),
        ("Rukarumel, Biologist", True),
        # NEGATIVE: an Or-wrapped GRAVEYARD-zone target (Emergency Weld) and
        # an Or-wrapped spell TARGET on an activated return (Takenuma) are
        # TARGET/zone context, not battlefield population context (CR 115.1
        # / 400.2) — the descent re-applies the same generic gate per
        # branch, so both stay excluded.
        ("Emergency Weld", False),
        ("Takenuma, Abandoned Mire", False),
        # NEGATIVE: Fettergeist's "sacrifice unless you pay {1} for each
        # other creature you control" scales a cost YOU pay with your own
        # team — a wide board makes the card WORSE (CR 608.2b resolution
        # instructions; the pay-per-creature is a tax, the inverse of a
        # payoff). The wrapped-count arm must never widen to reach a
        # you-pay unless-cost wrapper.
        ("Fettergeist", False),
    ],
)
def test_creatures_matter_w8_closer_batch(name, should_fire):
    assert (("creatures_matter", "you", "") in _idents(name)) is should_fire


# invariant: every card here gave this signal before; one left the list in the mend
@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        # ADR-0039 W8 FINISHER — PROMOTE: the last 53-card true-gap tail
        # closes this batch (a per-card node-path classifier bucketed the
        # full live_only=2373 set into six adjudicated shed classes +
        # this 53-card tail; see _creatures_matter's own docstring for
        # the exact final accounting).
        #
        # NEGATIVE — reinforcing pins for the six already-adjudicated
        # shed classes (2320 of the 2373, W4-W7 established, corpus-
        # reconfirmed this session):
        #
        # TOKEN-MAKER CROSS-OPEN (CR 111.1/111.2) — legacy's LOW regex
        # floor fires on ANY creature-token maker, structural or not; a
        # DROPPED/Unimplemented token node on OUR side changes nothing
        # about why legacy fires (already shed since W4 — Siege-Gang
        # Commander) — three fresh reps confirming the class stays wide.
        ("Maestros Diabolist", False),
        ("Tobias, Doomed Conqueror", False),
        ("Broken Visage", False),
        # cost-reduction's OWN dynamic/scaled condition (CR 601.2f) — the
        # SAME Avatar of Might boundary (a ModifyCost static's own
        # condition is a narrower, different care than a go-wide
        # payoff), reached here via the STATIC's ``affected: SelfRef`` +
        # ``mode.inner.mode: 'Reduce'`` shape directly rather than
        # through :func:`_creatures_matter_condition_filter`'s condition-
        # site walk — 8 new corpus members join the adjudicated class
        # this session (Ghalta / Khalni Hydra / Spectral Denial / Temur
        # Battlecrier / The Pride of Hull Clade / Walking Skyscraper /
        # Towashi Guide-Bot / Mobilized District), two pinned here.
        ("Ghalta, Primal Hunger", False),
        ("Khalni Hydra", False),
        # SELF-CDA / self-only scaling (CR 604.3/613.4a characteristic-
        # defining, or CR 613.4c a self-targeted continuous ADD — either
        # way ``affected: SelfRef``, never the generic team) — the
        # Towering Gibbon precedent (role=="static" self-referential
        # computation of the permanent's OWN characteristic, not a
        # payoff distributed to the team).
        ("Moon-Vigil Adherents", False),
        # GRAVEYARD-ZONE population (CR 400.2 zone distinction) — the
        # Wire Surgeons / Kathril precedent: "for each black creature
        # card in your GRAVEYARD" fails the generic filter's InZone
        # guard the same way.
        ("Crypt of Agadeem", False),
        # CHOSEN-TYPE-RESTRICTED population (CR 205.3 tribal philosophy)
        # — "for each creature you control OF THE CHOSEN TYPE" is a
        # tribal-parameterized POPULATION (type_matters territory),
        # contrast Rukarumel (True, w8_closer_batch above) where the
        # chosen type is what's GRANTED to an already-generic population,
        # not what's counted.
        ("Kindred Charge", False),
        #
        # POSITIVE — three genuine-gap closing mechanisms:
        #
        # (1) Formidable activation-restriction condition (CR 602.5 —
        # "can't begin to activate a prohibited ability"; CR 207.2c —
        # "Formidable" itself is an ability word with no independent
        # rules meaning): phase's OWN bespoke
        # ``CreaturesYouControlTotalPowerAtLeast`` condition tag, read
        # via :func:`_creatures_matter_formidable_condition`.
        ("Atarka Beastbreaker", True),
        ("Circle of Elders", True),
        ("Dragon-Scarred Bear", True),
        ("Glade Watcher", True),
        # (2) tiny typed container-descent reads (genuinely typed data
        # the crosswalk simply wasn't reading one field deeper — not a
        # bridge, no phase gap involved): a FlipCoin win-branch
        # DealDamage count operand (Goblin Lyre, CR 107.3) and a
        # reanimation target filter's nested Cmc-property count operand
        # (Unforgiving One, CR 107.3 — "modified creatures you control"
        # reads as generic the same way a power-threshold filter does).
        ("Goblin Lyre", True),
        ("Unforgiving One", True),
        # (3) ledgered bridges (bridge_ledger.py, ADR-0039 W8 finisher
        # section) for the residual grammar-straggler / dropped-clause /
        # mis-scoped-grant idioms: Lightning Runner's absence-proof
        # "untap all creatures you control" (CR 701.26), Superior
        # Numbers' excess-count comparator, Sovereign Okinec Ahau's
        # per-creature counter distribution, Whisperwood Elemental's
        # face-up team-grant residue and Moku's mis-scoped SelfRef haste
        # grant. Candlekeep Inspiration's mass base-P/T setter is typed by
        # our own parser (CR 613.4b).
        ("Lightning Runner", True),
        ("Superior Numbers", True),
        ("Sovereign Okinec Ahau", True),
        ("Whisperwood Elemental", True),
        # (4) bridges retired at phase v0.104.0, now structural: Duskana's
        # per-base-2/2 draw count is a typed ``Ref`` count, and Siege
        # Behemoth's per-creature unblocked assignment is an
        # ``AssignDamageAsThoughUnblocked`` modification over the team.
        ("Duskana, the Rage Mother", True),
        ("Siege Behemoth", True),
        ("Candlekeep Inspiration", True),
    ],
)
def test_creatures_matter_w8_finisher_batch(name, should_fire):
    assert (("creatures_matter", "you", "") in _idents(name)) is should_fire


# invariant: the ledger row retired here gave the same signal
def test_the_haste_grant_is_read_by_our_parser():
    """Moku, Meandering Drummer's "creatures you control gain haste" is written by our
    own parser over the record, so it takes the corrected path, not the raw tree."""
    idents = _idents_as_typed("Moku, Meandering Drummer", lambda _rec: None)
    assert ("creatures_matter", "you", "") in idents


@pytest.mark.parametrize(
    ("name", "ident", "should_fire"),
    [
        ("Padeem, Consul of Innovation", ("artifacts_matter", "you", ""), True),
        ("Enlightened Tutor", ("artifacts_matter", "you", ""), True),  # composite
        ("Enlightened Tutor", ("enchantments_matter", "you", ""), True),
        # An artifact-token MAKER is a doer (treasure_makers / food_makers), never
        # the artifacts_matter payoff.
        ("Dockside Extortionist", ("artifacts_matter", "you", ""), False),  # Treasure
        ("Bartered Cow", ("artifacts_matter", "you", ""), False),  # Food token
        # Edict over-fire: "each opponent sacrifices an artifact or enchantment" is a
        # you-controlled-subject phase mislabel — must NOT open either type lane.
        ("Tribute to the Wild", ("artifacts_matter", "you", ""), False),
        ("Tribute to the Wild", ("enchantments_matter", "you", ""), False),
    ],
)
def test_artifacts_enchantments_matter(name, ident, should_fire):
    assert (ident in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Foul-Tongue Shriek", True),  # count of attacking creatures you control
        ("Aetherize", False),  # "all attacking creatures" (controller any) — removal
    ],
)
def test_attack_matters_controller_gate(name, should_fire):
    assert (("attack_matters", "you", "") in _idents(name)) is should_fire


def test_tapped_matters_fires():
    assert ("tapped_matters", "you", "") in _idents("Toil to Renown")


# ── recall-completion b1: genuine payoff arms (ADR-0034 role-aware) ────────────


def test_attack_matters_attacks_trigger():
    """recall-completion b1: an ``attacks`` trigger-event is an attack_matters
    payoff — Accorder Paladin's battle-cry trigger, Isshin's attack-doubling. The
    SIBLING doer/type lanes stay byte-unmoved (no re-conflation)."""
    assert ("attack_matters", "you", "") in _idents("Accorder Paladin")
    assert ("attack_matters", "you", "") in _idents("Isshin, Two Heavens as One")
    # sibling lanes on Accorder Paladin are unchanged (combat-buff doer + type)
    assert {"combat_trigger_boost", "type_matters"} <= _keys("Accorder Paladin")


def test_spellcast_matters_trigger_and_prowess():
    """recall-completion b1: a you-cast ``cast_spell`` trigger over a typed
    noncreature subject (Talrand, Young Pyromancer) and the Prowess keyword (Abbot
    of Keral Keep) fire spellcast_matters; the token/type sibling lanes are
    unchanged."""
    assert ("spellcast_matters", "you", "") in _idents("Talrand, Sky Summoner")
    assert ("spellcast_matters", "you", "") in _idents("Young Pyromancer")
    assert ("spellcast_matters", "you", "") in _idents("Abbot of Keral Keep")
    # Talrand's token/type doer lanes stay byte-unmoved
    assert ("token_maker", "you", "Drake") in _idents("Talrand, Sky Summoner")


def test_plus_one_matters_counters_scaler():
    """recall-completion b1: a ``CountersOn`` P1P1 count-operand ("for each +1/+1
    counter on ~" — Mycoloth) fires plus_one_matters; its plus_one_makers /
    token_maker doer siblings stay byte-unmoved."""
    assert ("plus_one_matters", "you", "") in _idents("Mycoloth")
    assert {"plus_one_makers", "token_maker"} <= _keys("Mycoloth")


def test_tokens_matter_created_trigger_and_count():
    """recall-completion b1: a ``TokenCreated`` trigger (Akim) and a Token-predicate
    count-operand (Audience with Trostani) fire tokens_matter."""
    assert ("tokens_matter", "you", "") in _idents("Akim, the Soaring Wind")
    assert ("tokens_matter", "you", "") in _idents("Audience with Trostani")


def test_ltb_matters_self_leaves_trigger():
    """recall-completion b1: a SelfRef self-LTB value trigger (Skyclave Apparition
    — "when this leaves the battlefield, create a token") fires ltb_matters — no
    separate self_ltb lane, so no re-conflation."""
    assert ("ltb_matters", "you", "") in _idents("Skyclave Apparition")


def test_power_matters_ferocious_condition():
    """recall-completion b1: a Ferocious power-threshold CONDITION ("as long as you
    control a creature with power 4 or greater" — Beastbond Outcaster) fires
    power_matters via the condition-site read; low_power_matters must NOT (GE/GT
    only)."""
    assert ("power_matters", "you", "") in _idents("Beastbond Outcaster")
    assert "low_power_matters" not in _keys("Beastbond Outcaster")


def test_tapped_matters_static_anthem():
    """recall-completion b1: a static anthem over your tapped creatures ("other
    tapped creatures you control have indestructible" — Adept Watershaper) fires
    tapped_matters (the effect-only arm skipped statics)."""
    assert ("tapped_matters", "you", "") in _idents("Adept Watershaper")


def test_death_matters_morbid_condition():
    """recall-completion b1: the morbid "if a creature died this turn" family (Bone
    Picker) fires death_matters scope "any" via the byte-identical kept mirror."""
    assert ("death_matters", "any", "") in _idents("Bone Picker")


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Karn's Bastion", True),  # proliferate
        ("Aether Snap", True),  # kindless "remove all counters"
        ("Bioshift", True),  # counter MOVE
        ("Tangle Wire", False),  # fade-counter remove (kind set) — excluded
    ],
)
def test_any_counter_makers_kind_gate(name, should_fire):
    assert (("any_counter_makers", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Hapatra, Vizier of Poisons", True),  # M1M1 placement
        ("Cathars' Crusade", False),  # P1P1 placement — the +1/+1 lane, not this
    ],
)
def test_minus_counters_matter_kind_gate(name, should_fire):
    assert (("minus_counters_matter", "you", "") in _idents(name)) is should_fire


def test_minus_counters_matter_cost_embedded_placement():
    """ADR-0038 W3 batch 4: Devoted Druid's "Put a -1/-1 counter on this
    creature: Untap this creature" places the ``PutCounter`` inside the
    ability's OWN ``EffectCost``, invisible to ``effect_concepts`` (which
    reads only the payoff chain) — a full node walk over the unit still
    finds it. CR 601.2b (effect costs) / 122.1."""
    assert ("minus_counters_matter", "you", "") in _idents("Devoted Druid")


def test_minus_counters_matter_persist_enter_with_counters():
    """ADR-0038 W3 batch 4: Kitchen Finks' Persist ("return it to the
    battlefield ... with a -1/-1 counter on it") carries the M1M1 entry on
    the re-entry ``ChangeZone``'s ``enter_with_counters`` field in v0.20.0's
    mirror — a substrate SHAPE change from the legacy adapter's discrete
    ``PutCounter`` Effect, not a lane gap. Persist's OWN reminder text is
    entirely parenthetical, so only this structural read reaches it (the
    kept-mirror text fallback can't — reminder-stripped). CR 122.6/702.79a."""
    assert ("minus_counters_matter", "you", "") in _idents("Kitchen Finks")


def test_minus_counters_matter_kept_mirror_replacement_dampener():
    """ADR-0038 W3 batch 4: Vizier of Remedies' "-1/-1 counters minus one
    are put on it instead" is a counter-quantity REPLACEMENT (CR 614), not a
    ``PutCounter`` placement itself — recovered by the legacy's own
    "-1/-1 counter" kept-mirror text fallback (the CARES-ABOUT residue,
    matching the ``_signals_ir`` two-arm identity). CR 122.1/614."""
    assert ("minus_counters_matter", "you", "") in _idents("Vizier of Remedies")


@pytest.mark.parametrize("name", ["Inspiring Call", "Bioshift"])
def test_plus_one_matters_structural_arms(name):
    assert ("plus_one_matters", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W4 giant batch (CR 122.1) — a mass STATIC grant whose OWN
        # ``affected`` names a P1P1-bearing filter directly (Outlast's tribal
        # anthem idiom, mirrors ``_any_counter_matters``'s Rishkar arm gated
        # to P1P1 instead of Any).
        "Abzan Falconer",
    ],
)
def test_plus_one_matters_static_affected_arm(name):
    assert ("plus_one_matters", "you", "") in _idents(name)


def test_plus_one_matters_trigger_valid_card_arm():
    """Marchesa, the Black Rose (CR 122.1 / 603.2): "whenever a creature you
    control with a +1/+1 counter on it dies" rides the DIES trigger's own
    ``valid_card`` filter — mirrors ``_any_counter_matters``'s counter-HAVE
    trigger arm, gated to P1P1 instead of Any."""
    assert ("plus_one_matters", "you", "") in _idents("Marchesa, the Black Rose")


def test_plus_one_matters_has_counters_condition_arm():
    """Lightwalker (CR 604.2): "~ has flying as long as it has a +1/+1
    counter on it" is a whole-unit static CONDITION (``HasCounters``) riding
    ``SelfRef`` — no subject/count-operand filter exists for the other arms
    to read."""
    assert ("plus_one_matters", "you", "") in _idents("Lightwalker")


@pytest.mark.parametrize("name", ["Triskelion", "Walking Ballista"])
def test_plus_one_matters_removecounter_cost_arm(name):
    """Triskelion / Walking Ballista (CR 118.7): "Remove a +1/+1 counter
    from ~: …" is a P1P1-kind ``RemoveCounter`` activation COST — a +1/+1
    counter sink/outlet, mirrors ``_counter_manipulation``'s
    ``iter_cost_leaves`` walk."""
    assert ("plus_one_matters", "you", "") in _idents(name)


def test_plus_one_matters_mirrorvariant_counter_filter_arm():
    """Fathom Mage (CR 122.1 / 603.2): "Whenever a +1/+1 counter is put on
    ~, you may draw a card" is a THRESHOLD-less ``counter_added`` trigger —
    no Saga chapter number, so the mirror runtime loads its ``counter_filter``
    as an untagged single-field ``MirrorVariant`` rather than the full
    struct. :func:`trigger_counter_filter` (``_card_ir/crosswalk.py``) reads
    both encodings."""
    assert ("plus_one_matters", "you", "") in _idents("Fathom Mage")


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W4 giant batch — NOT ported: a ``counter_added`` trigger
        # whose kind is anything OTHER than P1P1. Legacy's OWN
        # ``_PAYOFF_TRIGGER_KEYS["counter_added"]`` row fires plus_one_matters
        # UNCONDITIONALLY on every ``counter_added`` trigger with NO kind
        # gate — a Saga's lore-counter chapter has nothing to do with +1/+1
        # counters (CR 715.2b vs 122.1); Nest of Scarabs / Hapatra fire off a
        # -1/-1-counter trigger (CR 122.1 kind carries the distinction).
        # Deliberately negative-pinned.
        "The War in Heaven",
        "Nest of Scarabs",
        "Hapatra, Vizier of Poisons",
    ],
)
def test_plus_one_matters_excludes_non_p1p1_counter_added_trigger(name):
    assert "plus_one_matters" not in _keys(name)


def test_plus_one_matters_excludes_kind_agnostic_have_reference():
    """The Swarmlord (CR 122.1): "whenever a creature you control with a
    counter on it dies" carries an explicit ``Any``-kind Counters predicate
    on its DIES trigger's ``valid_card`` (the SAME structural node
    ``any_counter_matters`` correctly reads via
    ``test_any_counter_matters_trigger_valid_card_arm``) — legacy's
    per-ability ``project._narrow_counter_refs`` regex (``_P1P1_HAVE_REF``)
    carries a kind-agnostic "with/has a counter on it" alternative despite
    its "+1/+1-counter ref recovery" framing, double-tagging plus_one_matters
    even though the referenced kind is explicitly Any. Deliberately
    negative-pinned — a kind-agnostic reference belongs to
    any_counter_matters, not here."""
    assert "plus_one_matters" not in _keys("The Swarmlord")
    assert ("any_counter_matters", "you", "") in _idents("The Swarmlord")


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W5 tails (CR 603.4, intervening "if"): a TRIGGER's own
        # ``HasCounters(P1P1)`` condition — the static-only HasCounters arm
        # (test_plus_one_matters_has_counters_condition_arm, Lightwalker)
        # widened to read off ANY unit origin via the shared
        # ``iter_condition_sites``/``_condition_leaves`` descent, so a
        # trigger's own upkeep-condition self-reference reaches it too.
        "Sarulf, Realm Eater",
        "Ingenious Prodigy",
    ],
)
def test_plus_one_matters_trigger_own_has_counters_condition_arm(name):
    assert ("plus_one_matters", "you", "") in _idents(name)


def test_plus_one_matters_static_is_present_condition_arm():
    """Prehistoric Turtlesaurus (CR 604.2 / 601.2f): "This spell costs {1}
    less to cast if you control a creature with a +1/+1 counter on it" rides
    an ``IsPresent`` static CONDITION (not ``HasCounters``) — the SAME
    condition-site descent, widened to also read the ``IsPresent`` tag."""
    assert ("plus_one_matters", "you", "") in _idents("Prehistoric Turtlesaurus")


def test_plus_one_matters_static_cant_attack_has_counters_condition():
    """Slumbering Dragon (CR 604.2): "This creature can't attack or block
    unless it has five or more +1/+1 counters on it" is a static CantAttack
    restriction gated by a ``HasCounters(P1P1)`` condition — a genuine
    beyond-legacy gain (a live corpus re-measure shows crosswalk-only, not
    reproduced by legacy's regex)."""
    assert ("plus_one_matters", "you", "") in _idents("Slumbering Dragon")


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W5 tails — a gap-marker TEXT fallback narrowly scoped to
        # the SAME unit's own description/text field (never the whole-card
        # raw): Pipsqueak's condition decorates as ``Not(Unrecognized(text=
        # …))`` (a raw parse residue, CR 122.1's kind carried only in the
        # text); Skarrgan Hellkite's "Activate only if ~ has a +1/+1 counter
        # on it" decorates as an EMPTY ``RequiresCondition`` (CR 602.5, no
        # captured payload). A full commander-legal corpus census found
        # exactly these 2 cards (3 printings) matching the marker+text gate.
        "Pipsqueak, Rebel Strongarm",
        "Skarrgan Hellkite",
    ],
)
def test_plus_one_matters_gap_marker_text_fallback(name):
    assert ("plus_one_matters", "you", "") in _idents(name)


def test_plus_one_matters_counter_added_this_turn_qty_arm():
    """Iridescent Hornbeetle (CR 122.1): "create a token for each +1/+1
    counter you've put on creatures under your control this turn" is a
    ``CounterAddedThisTurn`` qty node — a THIS-TURN placement tally, a
    sibling of the ``CountersOn`` live-board-state count the existing arm
    reads, but with the kind riding a nested ``counters.data`` field
    instead of a bare ``counter_type`` string."""
    assert ("plus_one_matters", "you", "") in _idents("Iridescent Hornbeetle")


def test_plus_one_matters_excludes_maker_only_conflation():
    """Scholar of New Horizons (CR 122.1): "This creature enters with a
    +1/+1 counter on it" is a pure P1P1 PLACEMENT — no cares-about text of
    its own (its OTHER ability's "Remove a counter from a permanent you
    control" cost is kind-agnostic Any, not P1P1-specific). Legacy's
    conflated plus_one_matters fires on ANY p1p1 placement; the crosswalk
    correctly splits maker from matters (mirrors the ADR-0038 W4
    any_counter_matters/any_counter_makers split) — deliberately
    negative-pinned. ``plus_one_makers`` fires instead."""
    assert "plus_one_matters" not in _keys("Scholar of New Horizons")
    assert ("plus_one_makers", "you", "") in _idents("Scholar of New Horizons")


def test_plus_one_matters_modify_cost_spell_filter_targets_arm():
    """Titanic Brawl (CR 601.2f): "This spell costs {1} less to cast if it
    TARGETS a creature you control with a +1/+1 counter on it" nests the
    P1P1 predicate inside a ``ModifyCost`` static's ``spell_filter`` OWN
    ``Targets`` property — distinct from Prehistoric Turtlesaurus's
    top-level ``IsPresent`` condition (that card cares about a creature you
    control anywhere; this one cares specifically about the spell's own
    target)."""
    assert ("plus_one_matters", "you", "") in _idents("Titanic Brawl")


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W6 endgame — a P1P1 self-count THRESHOLD condition rides
        # ``QuantityCheck`` (CR 122.1), a DIFFERENT node shape from the
        # HasCounters/IsPresent condition leaves the W5 tails arm already
        # reads: ``lhs`` is a ``Ref`` wrapping a ``CountersOn`` qty (the SAME
        # qty tag the pump-scaling arm reads off an effect's count operand,
        # here riding a condition's comparison operand instead). Incubation
        # Druid's activated-ability sub_ability condition ("If this creature
        # has a +1/+1 counter on it, add three mana instead") hits the
        # ``ConditionInstead``-WRAPPED shape (CR 601.2f "instead" variant —
        # unwrapped locally, not via the shared ``_condition_leaves`` helper,
        # since the corpus's 101 ConditionInstead-wrapping-QuantityCheck
        # instances span many unrelated conditions); Dual-Sun Technique and
        # Oblivion's Hunger hit the BARE (unwrapped) ``QuantityCheck`` shape.
        # Non-P1P1 kinds (depletion/lore/quest/soul/time/landmark/omen/point
        # — a full corpus scan) correctly gate out via the ``counter_type``
        # check.
        "Incubation Druid",
        "Dual-Sun Technique",
        "Oblivion's Hunger",
    ],
)
def test_plus_one_matters_quantity_check_condition_arm(name):
    assert ("plus_one_matters", "you", "") in _idents(name)


def test_a_punisher_of_counters_is_no_counters_payoff():
    """Bring Low deals 5 damage and not 3 where the creature it is aimed at has a +1/+1
    counter: typed (``parked_sentences``), the guard asks it of the target, an
    opponent's, and a deck that puts counters on its own creatures gains nothing."""
    assert ("plus_one_matters", "you", "") not in _idents("Bring Low")


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W6 endgame — NOT ported: the CDA "power greater than its
        # base power" text idiom legacy's ``_P1P1_HAVE_REF`` regex treats as
        # a +1/+1-counter proxy. CR 208.4b: "power greater than base power"
        # is a comparison against the LAYER-applied current value, true for
        # ANY power-increasing effect (a temporary pump spell, a static
        # anthem, Evolve) — a +1/+1 counter is only ONE of several possible
        # causes, so the state itself carries no counter KIND (CR 122.1) and
        # is not a genuine counter reference at all. Deliberately
        # negative-pinned across all three corpus members.
        "Baird, Argivian Recruiter",
        "Kutzil, Malamet Exemplar",
        "Ms. Marvel, Elastic Ally",
    ],
)
def test_plus_one_matters_excludes_power_greater_than_base_power_cda(name):
    assert "plus_one_matters" not in _keys(name)


def test_plus_one_matters_excludes_no_counters_eq0_predicate():
    """Hindervines (CR 122.1): "Prevent all combat damage ... by creatures
    with NO +1/+1 counters on them" carries a P1P1 predicate with the EQ-0
    "no counters" comparator — the INVERSE of a counter-caring payoff (an
    absence punisher, not a build-around). :func:`counter_pred_kinds`
    deliberately excludes the EQ-0 form corpus-wide (shared by every counter
    lane, not just this one) — deliberately negative-pinned."""
    assert "plus_one_matters" not in _keys("Hindervines")


def test_plus_one_matters_excludes_valid_source_any_kind_reference():
    """Yathan Tombguard (CR 122.1 / 603.2): "Whenever a creature you control
    with a counter on it deals combat damage to a player, ..." rides a
    ``deals_damage`` trigger's ``valid_source`` field (the damage SOURCE'S
    own watched filter) — a DIFFERENT field from the ``counter_added`` /
    ``dies``-style triggers' ``valid_card`` the existing kind-agnostic-HAVE
    exclusion (test_plus_one_matters_excludes_kind_agnostic_have_reference)
    already covers. The Counters predicate here is explicit ``Any`` kind, so
    it's the SAME shed class (a kind-agnostic reference is not a +1/+1
    payoff), just a structurally distinct node shape — deliberately
    negative-pinned as a second representative."""
    assert "plus_one_matters" not in _keys("Yathan Tombguard")


def test_plus_one_matters_excludes_static_parse_failure_kind_agnostic_reference():
    """Winged Hive Tyrant (ADR-0039 W8, CR 122.1): "Other creatures you
    control with counters on them have flying and haste" fails phase's
    static parser entirely (the SAME ``static_structure`` residue shape
    Rock Hydra's ``plus_one_rock_hydra_static_parse_failure`` bridge
    reads) — but the residue text itself is kind-agnostic ("counters", no
    "+1/+1" anywhere on the card), the SAME kind-mismatch shed class
    already adjudicated as an over-fire (The Swarmlord / Yathan Tombguard)
    — a third representative, this time via an unstructured residue
    rather than a typed node. The bridge's own match is narrowly scoped
    to P1P1-specific text, so it correctly does NOT fire here. No sibling
    lane fires either (any_counter_matters has the SAME structural gap —
    the whole line is an unreadable residue, not just the P1P1-kind
    portion — out of scope for this narrowly-P1P1-scoped bridge, a
    correct shed rather than a mis-routed member)."""
    assert "plus_one_matters" not in _keys("Winged Hive Tyrant")


def test_plus_one_matters_rock_hydra_static_parse_failure_bridge():
    """Rock Hydra (ADR-0039 W8, CR 122.1): "For each 1 damage that would
    be dealt to ~, if it has a +1/+1 counter on it, remove a +1/+1
    counter from it and prevent that 1 damage" fails phase's static
    parser entirely (``Unimplemented(name='static_structure')``) — no
    typed HasCounters/QuantityCheck condition node exists anywhere for
    the structural condition-site arms to reach. Ledgered bridge
    ``plus_one_rock_hydra_static_parse_failure``."""
    assert ("plus_one_matters", "you", "") in _idents("Rock Hydra")


def test_plus_one_matters_rumbling_ruin_count_operand_recovered():
    """Rumbling Ruin (ADR-0039 grammar sprint task #82, CR 122.1): "When ~
    enters, count the number of +1/+1 counters on creatures you control.
    Creatures your opponents control with power less than or equal to
    that number can't block this turn" — phase's trigger parser
    recognizes the ETB shape but drops the counting clause as
    ``Unimplemented(name='count')``. ``clause_grammar``'s
    ``count_operand`` verb + ``recovery.ALLOWLIST`` now re-decorate the
    residue (``recovered_by="count_operand"``); ``_plus_one_matters``
    reads it via a dedicated ``recovered_by``-gated arm, kind-checked on
    the raw ("+1/+1 counter" text) — structural, no bridge lookup.
    Formerly the ``plus_one_rumbling_ruin_count_unimplemented`` bridge
    (retired this sprint)."""
    assert ("plus_one_matters", "you", "") in _idents("Rumbling Ruin")


def test_plus_one_matters_deepwood_denizen_cost_reduction():
    """Deepwood Denizen (CR 118.7 / 122.1): "{5}{G}, {T}: Draw a card. This
    ability costs {1} less to activate for each +1/+1 counter on creatures you
    control". Through v0.118.0 the reduction parked as a residue the
    ``counter_cost_reduction`` recovery token re-decorated; since phase v0.131.0
    it is the ability's own ``cost_reduction``, whose ``count`` is a
    ``Ref{CountersOnObjects{counter_type: P1P1}}`` over creatures you control —
    read beside the ``cost_reduction_count_filters`` arm (a counted filter
    carrying a +1/+1-counter predicate)."""
    assert ("plus_one_matters", "you", "") in _idents("Deepwood Denizen")


def test_plus_one_matters_reads_a_spells_additional_counter_cost():
    """Hierophant Bio-Titan (CR 601.2b): "As an additional cost to cast this
    spell, you may remove any number of +1/+1 counters from among creatures you
    control" is a typed P1P1 ``RemoveCounter`` in the spell's
    ``additional_cost`` since phase v0.118.0, read off the unit's cost concepts.
    Formerly the ``plus_one_hierophant_previouseffectamount_dropped_kind``
    bridge (the kind was lost in a ``PreviousEffectAmount`` scaler)."""
    assert ("plus_one_matters", "you", "") in _idents("Hierophant Bio-Titan")


def test_plus_one_matters_tetravus_removecounter_token_pair():
    """Tetravus (ADR-0039 grammar sprint task #82, CR 122.1): "you may
    remove any number of +1/+1 counters from ~. If you do, create that
    many ... tokens" is a typed P1P1 ``RemoveCounter`` EFFECT (not an
    activation cost — the existing Shape-5 arm only reads
    ``unit.node.cost``, CR 118.7) paired with a ``Token`` effect whose
    count Refs the SAME removed amount via ``EventContextAmount`` — a
    counter-to-token CONVERSION idiom read via a dedicated pairing arm
    (fully typed/structural, no recovery involved). A corpus check
    confirmed this pairing is the genuinely distinct shape: 39
    commander-legal cards carry a P1P1 RemoveCounter effect outside any
    cost, but the other 38 (Phantom-cycle evasion drain, Clockwork-cycle
    counter-draining activated abilities, Protean Hydra's self-shrink,
    ...) are NOT counter-to-token conversions and correctly stay
    unserved — a bare unscoped EFFECT-chain widening was rejected as an
    over-fire risk. Formerly the
    ``plus_one_tetravus_removecounter_token_pair`` bridge (retired this
    sprint)."""
    assert ("plus_one_matters", "you", "") in _idents("Tetravus")


def test_any_counter_matters_predicate_arm():
    assert ("any_counter_matters", "you", "") in _idents("Concord with the Kami")


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 3 — the PUMP arm's dynamic count-operand QTY node
        # (CR 122.1): Luxior's ``AddDynamicPower(value=Ref(qty=CountersOn))``
        # (kind-agnostic, "for each counter on it") and Withering Hex's
        # scaled-Multiply debuff form (``AddDynamicPower(value=Multiply(factor=-1,
        # inner=Ref(qty=CountersOn(counter_type='plague'))))`` — a NAMED kind,
        # still routes here since its raw isn't "+1/+1 counter" text).
        "Luxior, Giada's Gift",
        "Withering Hex",
    ],
)
def test_any_counter_matters_pump_qty_arm(name):
    assert ("any_counter_matters", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 3 — a mass STATIC restriction/grant whose OWN
        # ``affected`` names the counter-bearing filter directly (CR 122.1):
        # Rishkar's "each creature you control with a counter on it has …"
        # (a whole-unit static, not a per-modification concept).
        "Rishkar, Peema Renegade",
        # Nils's "each creature with one or more counters on it can't attack
        # you …" — the SAME whole-unit static shape, a restriction not a grant.
        "Nils, Discipline Enforcer",
        # A one-shot conferred grant nested inside a ``GenericEffect``'s OWN
        # ``static_abilities`` (Baxter's keyword-flying grant; Bulwark Ox's
        # hexproof/indestructible grant) — descended via ``iter_static_defs``.
        "Baxter, Fly in the Ointment",
        "Bulwark Ox",
    ],
)
def test_any_counter_matters_static_descent_arms(name):
    assert ("any_counter_matters", "you", "") in _idents(name)


def test_any_counter_matters_beyond_legacy_gain():
    """Perrie, the Pulverizer (ADR-0038 W3 batch 3, CR 122.1): a genuine
    counter-count pump ("+X/+X, where X is the number of different kinds of
    counters among permanents you control") the legacy ``old_ir_for`` MISSES —
    its own raw-text slice for this effect is 'gain trample and gets +X/+X'
    (the "where X is …" explanation clause lives elsewhere), so legacy's
    ``"counter" in raw.lower()`` gate never matches. The crosswalk reads the
    STRUCTURED ``CountersOnObjects`` qty node instead — a beyond-legacy gain,
    not an over-fire (never test-pinned against the legacy arm since it never
    fired there)."""
    assert ("any_counter_matters", "you", "") in _idents("Perrie, the Pulverizer")


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 4 (CR 122.1 / 603.2) — a counter-HAVE TRIGGER:
        # "whenever a creature you control with a counter on it dies" (The
        # Swarmlord, Puca's Covenant) / "... attacks" (Skyboon Evangelist) /
        # "... with counters on it dies" (Cleopatra) / "attack with one or
        # more creatures with counters on them" (Metropolis Angel). The
        # Counters:Any predicate rides the TRIGGER's own watched-object
        # filter (``valid_card``), never an effect/static filter.
        "The Swarmlord",
        "Cleopatra, Exiled Pharaoh",
        "Puca's Covenant",
        "Skyboon Evangelist",
        "Metropolis Angel",
    ],
)
def test_any_counter_matters_trigger_valid_card_arm(name):
    assert ("any_counter_matters", "you", "") in _idents(name)


def test_any_counter_matters_player_counter_poison_arm():
    """Mycosynth Fiend / Vishgraz, the Doomhive ("gets +1/+1 for each poison
    counter your opponents have", CR 122.1): the player-counter scale is a
    distinct qty node (``PlayerCounter``, ``kind`` field) from the
    permanent-scoped ``CountersOn``/``CountersOnObjects`` (``counter_type``
    field). Legacy fires any_counter_matters for Poison specifically."""
    assert ("any_counter_matters", "you", "") in _idents("Mycosynth Fiend")
    assert ("any_counter_matters", "you", "") in _idents("Vishgraz, the Doomhive")


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 4 — Experience carries its OWN dedicated lane
        # (experience_matters, ADR-0034) and must NOT also open
        # any_counter_matters via the PlayerCounter qty arm above — the
        # corpus's only other PlayerCounter kind (Poison) legitimately does.
        "Kalemne, Disciple of Iroas",
        "Kelsien, the Plague",
        "Minthara, Merciless Soul",
        "Azula, Ruthless Firebender",
    ],
)
def test_any_counter_matters_excludes_experience_counter(name):
    assert "any_counter_matters" not in _keys(name)


def test_any_counter_matters_reads_a_made_tokens_static():
    """Moira Brown, Guide Author (CR 122.1): the made token's own static
    ("Equipped creature gets +1/+1 for each quest counter among permanents you
    control") sits two levels under the unit (trigger → make_token effect → the
    token's ``static_abilities``); its ``CountersOnObjects`` scale is read
    there."""
    assert ("any_counter_matters", "you", "") in _idents("Moira Brown, Guide Author")


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 4 (CR 122.1) — beyond-legacy GAINS. All four share
        # the "each creature you control with a counter on it has/gains
        # <keyword>" static shape, which the crosswalk already reads
        # structurally via the SAME whole-unit static ``affected`` arm that
        # fires for Rishkar/Nils. Legacy MISSES this class: its
        # ``_mass_creature_grant_marker`` regex fallback requires the bare
        # PLURAL phrase "creatures you control" immediately followed by
        # gain/have (project.py's ``_BARE_CREATURES_YOU_CONTROL`` anchor) —
        # "each creature you control WITH A COUNTER ON IT has ward {1}" is
        # singular AND carries an intervening modifier clause, so the regex
        # never matches, and the OLD IR's structured keyword-grant markers
        # (``_mass_creature_grant_marker`` / ``_global_ability_grant_markers``)
        # synthesize a BARE ``Creature`` filter for the grant target,
        # dropping the Counters predicate entirely — legacy never had a path
        # to see it. Root-caused this session (2026-07): Rishkar/Nils fire
        # because THEIR phase parse is a Boost/GenericEffect with a real
        # structured Counters-predicate subject the old IR's effect-subject
        # read (``_signals_ir`` ~8591) already covers; these four are
        # GrantStaticAbility shapes the old IR's marker-synthesis simplifies
        # away. A genuine crosswalk improvement, not an over-fire.
        "Cathedral Acolyte",
        "Innkeeper's Talent",
        "Iroh, Dragon of the West",
        "Matt Murdock, Justice Seeker",
        "Michelangelo, Mutant BFF",
    ],
)
def test_any_counter_matters_keyword_grant_beyond_legacy_gain(name):
    assert ("any_counter_matters", "you", "") in _idents(name)


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Control Magic", True),  # ChangeController static — theft
        ("Act of Treason", True),  # GainControl effect — theft
        ("Donate", False),  # GiveControl (you give your own away)
        ("Brooding Saurian", False),  # Owned reset (each player regains own)
    ],
)
def test_gain_control_theft_vs_donate_reset(name, should_fire):
    assert (("gain_control", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "ident"),
    [
        ("Dockside Extortionist", ("treasure_makers", "you", "")),
        ("Tireless Tracker", ("clue_makers", "you", "")),  # investigate
        ("Bartered Cow", ("food_makers", "you", "")),
        ("Voldaren Bloodcaster", ("blood_makers", "you", "")),
    ],
)
def test_resource_token_makers(name, ident):
    assert ident in _idents(name)


@pytest.mark.parametrize(
    "name",
    # genuine mills carrying the Scryfall ``Mill`` keyword (the field-lookup source)
    ["Stitcher's Supplier", "Glimpse the Unthinkable", "Hedron Crab"],
)
def test_mill_makers_fires(name):
    assert ("mill_makers", "any", "") in _idents(name)


def test_proliferate_makers_fires():
    assert ("proliferate_makers", "you", "") in _idents("Karn's Bastion")


def test_energy_makers_fires():
    assert ("energy_makers", "you", "") in _idents("Aetherworks Marvel")


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Stoneforge Mystic", True),  # Equipment-card tutor
        ("Kor Outfitter", True),  # attach ANOTHER Equipment onto a creature
        ("Bonesplitter", False),  # self-equip (the gear) — payload, not a maker
    ],
)
def test_voltron_makers_attach_other_vs_self(name, should_fire):
    assert (("voltron_makers", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 3 — the unattach maker idiom (CR 701.3d): a
        # structural ``Unattach`` cost (bare, self-unattach-as-a-COST idiom
        # — "{T}, Unattach ~: <effect>") nested inside a granted ability's
        # ``GrantAbility.definition``.
        "Leonin Bola",
        # a structural ``UnattachAll`` EFFECT whose ``attachment`` is NOT
        # SelfRef (stripping gear from an opponent's/any creature — the
        # Reconfigure self-toggle exclusion, CR 702.151j, does not apply).
        "Disarm",
        # the ``Attach`` gear resolved by a SIBLING effect in the SAME unit
        # (phase's ``ParentTarget``/``TriggeringSource`` back-reference is
        # POSITION-relative): a ``gain_control`` effect whose OWN ``target``
        # is directly ``Typed(Equipment)``.
        "Ogre Geargrabber",
        # …or a sibling ``TargetOnly`` node's own ``target`` directly
        # ``Typed(Equipment)`` (Stolen Uniform's two-target chain).
        "Stolen Uniform",
        # a ``ChangeZone`` reanimating an Aura/Equipment CARD onto the
        # battlefield (CR 303.4c/301.5c require such a card enter attached
        # — a fully STRUCTURAL tell via the target's own subtype, no text
        # idiom needed).
        "Hakim, Loreweaver",
        "One Last Job",  # a Spree mode with NO ability-level description at all
        # the SAME reanimate-with-attach idiom, but this card's ChangeZone
        # target is an UNRESOLVED back-reference (multi-hop) — the
        # LAST-RESORT per-ability description scan, gated on a Battlefield
        # ChangeZone existing in the SAME unit (never whole-card).
        "Unfinished Business",
        # the "aura/equipment you control becomes attached" trigger idiom:
        # phase has no structural trigger EVENT for this at all (an
        # unresolved ``mode=Unknown`` MirrorVariant) — the unit's own
        # description is the sole residue.
        "Siona, Captain of the Pyleas",
        "Eriette, the Beguiler",
        # a residual clause phase drops entirely into an ``Unimplemented``
        # node's OWN description (one clause, never cross-clause bleed).
        "Akiri, Fearless Voyager",  # "unattach an Equipment from a creature..."
        "Reckless Crew",  # "...you may attach an Equipment you control to it"
        "Liberated Livestock",  # the REVERSED "aura ... attached" word order
    ],
)
def test_voltron_makers_recovered_mechanisms(name):
    """ADR-0038 W3 batch 3 (CR 301.5/303.4/701.3d): voltron_makers recovers
    the unattach-maker / sibling-gear-attach / reanimate-with-attach /
    becomes-attached / Unimplemented-residue mechanisms the base structural
    gate above misses. Verified against the real Card IR this session; each
    card's phase records are stored in the card snapshot."""
    assert ("voltron_makers", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 3 — adjudicated SHEDS: legacy's own
        # ``VOLTRON_MAKER_REGEX`` over-fires on these via its bare
        # "(return|put)…aura…attached" branch, but NONE of the three
        # perform the CR 701.3a Attach action (take an Aura/Equipment/
        # Fortification and put it onto an object) — verified this session.
        "Animal Friend",  # COUNTS existing attachments (a payoff), no attach action
        "Portal of Sanctuary",  # a Bounce (return to hand), never an attach
        "Seedling Charm",  # a Bounce (return an Aura to its owner's hand)
    ],
)
def test_voltron_makers_sheds_no_attach_action(name):
    """ADR-0038 W3 batch 3 (CR 701.3a): a card whose text superficially
    matches the legacy "aura … attached" word idiom but performs no CR
    701.3a Attach action (a count of existing attachments, or a bounce)
    correctly does NOT open voltron_makers — an adjudicated shed of a
    legacy over-fire."""
    assert "voltron_makers" not in _keys(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 3 — adjudicated GAINS beyond the legacy Card
        # IR: ``Fumble``'s ``GainControlAll`` (Aura/Equipment subtype +
        # ``AttachedToRecipient``) then ``AttachAll`` to another creature
        # is the SAME "steal gear and reattach" pattern as Ogre Geargrabber
        # (CR 301.5/303.4/720), just as a MASS form legacy's own regex
        # doesn't recognize (`AttachAll` is a distinct phase tag from the
        # `Attach`/`attach` word regex branches). ``Auriok Survivors``'
        # ChangeZone-onto-battlefield Equipment reanimation is the SAME
        # structural tell as Hakim/One Last Job, just missed by legacy's
        # own ``VOLTRON_MAKER_REGEX`` (its "attach [target/all/…]
        # equipment/aura" branch requires the literal word "attach"
        # immediately, which "you may return target Equipment card... If
        # you do, you may attach it" does not satisfy at the right
        # position). Since phase v0.94.0 Fumble's "attach them to another
        # creature" is an Unimplemented plural_attachment_anaphor residue, so
        # the ledger row fumble_plural_attachment_anaphor serves it until
        # phase types the Attach again (this stays the membership pin).
        "Fumble",
        "Auriok Survivors",
    ],
)
def test_voltron_makers_structural_gains_beyond_legacy(name):
    """ADR-0038 W3 batch 3: a genuine CR 301.5/303.4/720 gear-attach action
    legacy's own regex/structural detector misses entirely — verified
    structurally correct against the real Card IR this session."""
    assert ("voltron_makers", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    ["Sram, Senior Edificer", "Reyav, Master Smith"],  # cast-spell / attachment-state
)
def test_voltron_matters_payoff(name):
    assert ("voltron_matters", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W5 tails — equip/reconfigure/fortify-ability cost reducers
        # (CR 702.6c / 601.2f): a ``ReduceAbilityCost`` static keyed on
        # ``equip`` (Bureau Headmaster, Fervent Champion, Éowyn) or a
        # granted cost-reduced Equip keyword (Nahiri, Storm of Stone).
        "Bureau Headmaster",
        "Fervent Champion",
        "Éowyn, Lady of Rohan",
        "Nahiri, Storm of Stone",
        # a ``SourceIsEquipped`` self-referential CONDITION gating a static
        # (CR 301.5c "as long as ~ is equipped" — Patriot, Auriok
        # Steelshaper, Cloud's double-trigger, Cloud's double strike).
        "Patriot, Young Avenger",
        "Auriok Steelshaper",
        "Cloud, Midgar Mercenary",
        "Cloud, Planet's Champion",
        # a cast-cost reducer whose spell_filter is Equipment/Aura (CR
        # 601.2f — Transcendent Envoy's Aura discount, Cid's Equipment/
        # Vehicle discount) or a granted Flash to Aura/Equipment spells
        # (CR 702.8a — Sigarda's Aid).
        "Transcendent Envoy",
        "Cid, Freeflier Pilot",
        "Sigarda's Aid",
        # the ability's OWN activation cost_reduction scaling on an
        # Equipment COUNT (Plate Armor's equip cost, CR 601.2f).
        "Plate Armor",
        # an attachment-STATE predicate on a trigger's CONDITION filter,
        # not valid_card/valid_source (Koll's dies-if-enchanted-or-equipped
        # gate, CR 301.5c/303.4b).
        "Koll, the Forgemaster",
        # a damage/count operand scaled on a bare Equipment COUNT — a
        # genuine "cares how much gear I have" tell, distinct from a bare
        # subtype on a TARGET/effect subject (Armed Response direct Ref;
        # Slash of Light's Sum of two counts; Nahiri, Heir of the
        # Ancients' Multiply-wrapped "twice the number of"). CR 107.3.
        "Armed Response",
        "Slash of Light",
        "Nahiri, Heir of the Ancients",
        # an ``Unrecognized``-condition text residue carrying the SAME
        # self-referential "is equipped" tell phase couldn't structure
        # (Enkira's "~ is equipped, it must be blocked"). CR 301.5c.
        "Enkira, Hostile Scavenger",
        # a static's own ``affected`` filter carrying the attachment-STATE
        # predicate — read off the (static_def, mod) pair, since
        # ``iter_concepts()`` yields the MODIFICATION as the concept node,
        # not the static def that carries ``affected`` (Hemlock Vial's
        # "each equipped creature", Blacksmith's Talent's ``HasAttachment``
        # anthem, Resistance Reunited's EquippedBy grant — all on a card
        # that is NOT itself an Equipment/Aura, so the self-payload
        # exclusion doesn't apply). CR 301.5c/303.4b.
        "Hemlock Vial",
        "Blacksmith's Talent",
        "Resistance Reunited",
    ],
)
def test_voltron_matters_recovered_mechanisms(name):
    """ADR-0038 W5 tails: voltron_matters recovers the equip/cast cost-
    reduction, SourceIsEquipped condition, trigger-condition-filter,
    ability cost_reduction, bare-count-scaling, and Unrecognized-residue /
    static-affected mechanisms the base structural gate misses. Each card's
    phase records are stored in the card snapshot."""
    assert ("voltron_matters", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W5 tails — adjudicated SHEDS: legacy's own
        # ``VOLTRON_PAYOFF_REGEX`` over-fires on these via its bare
        # ``equipment you control`` / ``equipped creature`` substring
        # branches, but NONE of them carry a genuine PAYOFF (a "cares
        # about attached gear" tell) — every one is either a voltron_
        # makers-only attach ACTION (CR 701.3a — the card PERFORMS the
        # attaching, it doesn't reward being attached) or a housekeeping
        # clause (Benevolent Blessing's "doesn't remove" carve-out is a
        # protection-timing clarification, CR 702.16e, not a build-around).
        # Verified this session against the real Card IR.
        "Hammer of Nazahn",  # ETB attach trigger only, no separate payoff
        "Battlefield Improvisation",  # "you may attach…Equipment…to it"
        "Nahiri, the Lithomancer",  # "[+2]: …attach an Equipment…to it"
        "Unexpected Request",  # "you may attach an Equipment…to that creature"
        "Armed and Armored",  # "Attach any number of Equipment…to it"
        "Super-Soldier Serum",  # attach-on-attack trigger, self Aura payload
        # (Goldwardens' Gambit's per-token attach is no payoff, but its affinity
        # for Equipment is: it counts your Equipment, CR 702.41a.)
        "Inventory Management",  # repeat-attach for each Aura/Equipment owned
        "Resolute Strike",  # "…you may attach an Equipment…to it"
        "Benevolent Blessing",  # protection carve-out, not a payoff
    ],
)
def test_voltron_matters_sheds_attach_action_or_housekeeping(name):
    """ADR-0038 W5 tails (CR 701.3a / 301.5c): a card whose text superficially
    matches the legacy "equipment/aura you control … attached" word idiom but
    performs no genuine payoff — either an attach ACTION (voltron_makers
    territory) or a non-build-around housekeeping clause — correctly does NOT
    open voltron_matters. Adjudicated sheds of a legacy over-fire."""
    assert "voltron_matters" not in _keys(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W5 tails — MANDATORY SHEDS (session-adjudicated): four
        # Unfinity "Guest" creatures whose ONLY conditional-keyword text
        # ("This creature has X as long as you control a stickered
        # permanent") has nothing to do with Equipment/Aura attachment.
        # Legacy's voltron_matters fires these ONLY via the LOW-confidence
        # bare "commander damage (CR 903.10a)" membership fallback — a
        # completely different notion ("is this creature a good body to
        # put gear on") than the crosswalk's structural PAYOFF gate
        # ("does this card care about attached gear"). The crosswalk never
        # implements that fallback, so these correctly stay off the lane.
        "Big Winner",
        "Croakid Amphibonaut",
        "Grabby Tabby",
        "Scared Stiff",
    ],
)
def test_voltron_matters_sheds_commander_damage_fallback(name):
    """ADR-0038 W5 tails: the legacy IR's bare commander-damage MEMBERSHIP
    fallback (power>=2, no other plan, CR 903.10a) is a different notion
    from voltron_matters' structural "cares about attached gear" PAYOFF gate
    — the crosswalk correctly never fires it. Mandatory sheds, adjudicated
    this session."""
    assert "voltron_matters" not in _keys(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W6 endgame — additional representatives of the 62-card
        # commander-damage MEMBERSHIP-fallback shed class (see
        # test_voltron_matters_sheds_commander_damage_fallback for the
        # original 4 Unfinity mandatory sheds). Every one of these fires
        # the legacy bare "no other plan + power>=2" fallback (CR 903.10a)
        # with NO other voltron_matters arm; the crosswalk correctly never
        # implements that fallback. Sliver-heavy because a tribal-lord
        # ability isn't itself a high-confidence "other plan" signal in
        # legacy's own IR-arm set. Verified this session against the real
        # Card IR.
        "Lymph Sliver",
        "Armor Sliver",
        "Ward Sliver",
        "Notion Thief",
        "Bogardan Hellkite",
        "Changeling Titan",
        "Ayumi, the Last Visitor",
    ],
)
def test_voltron_matters_sheds_commander_damage_fallback_w6(name):
    """ADR-0038 W6 endgame: further representatives of the mass commander-
    damage MEMBERSHIP-fallback shed class, corpus-verified against the real
    Card IR this session. CR 903.10a."""
    assert "voltron_matters" not in _keys(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W6 endgame — a trigger DEFINITION phase couldn't
        # structure AT ALL (an ``Unknown`` ``mode`` MirrorVariant carrying
        # only the raw clause, no reachable ``valid_card``/``condition``)
        # but whose own preserved ``description`` carries the SAME voltron
        # attachment-STATE tell the structural gate reads off a typed
        # filter elsewhere (Kassandra, Eagle Bearer: "Whenever a creature
        # you control with a legendary Equipment attached to it deals
        # combat damage to a player, draw a card" — the SAME Unknown-mode
        # node the combat-damage lanes already recover via
        # ``_unknown_mode_combat_damage_to_player``, extended here to
        # voltron_matters via ``_unknown_mode_voltron_attachment``). CR
        # 301.5c/303.4b.
        "Kassandra, Eagle Bearer",
        # a modal mode's own effect (a fully-structured CastFromZone, NOT
        # an Unimplemented) carrying a mana-value CONSTRAINT scaled on the
        # greatest mana value among Equipment — a ``Ref`` over an
        # ``Aggregate`` qty, which ``ref_count_filter`` doesn't cover (it
        # only unwraps ``ObjectCount``). Tetsuo, Imperial Champion: "cast
        # an instant or sorcery spell from your hand with mana value less
        # than or equal to the greatest mana value among Equipment
        # attached to it." CR 107.3/301.5c.
        "Tetsuo, Imperial Champion",
        # a mana ability's own ``restrictions`` list scoping the produced
        # mana to Equipment spells / an equip-ability activation (Ronin,
        # Shadow Stalker: "Spend this mana only to cast Equipment spells or
        # activate equip abilities") — correctly-parsed but previously
        # unread by the cost-REDUCER arms above. CR 106.6.
        "Ronin, Shadow Stalker",
    ],
)
def test_voltron_matters_recovered_mechanisms_w6(name):
    """ADR-0038 W6 endgame: voltron_matters recovers an Unknown-mode
    trigger's own text residue, a modal mode's Aggregate mana-value
    constraint, and a mana ability's Equipment-scoped restriction — three
    mechanisms the W5 tail characterized as genuine residual gaps
    (Kassandra's "trigger mode=Unknown", Tetsuo's "Aggregate-qty gap",
    Ronin's "nested mana-restriction-variant gap") that turned out to be
    closable off EXISTING typed nodes, corpus-verified this session (all
    three read ONLY the one node's own structured/preserved field, never a
    whole-card scan)."""
    assert ("voltron_matters", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W6 endgame — the SAME mana-restriction mechanism above,
        # on a non-creature LAND (proves the arm is unconditional, not
        # creature-gated) and on a card that already fired voltron_matters
        # via a DIFFERENT arm (proves the new arm is additive, not a
        # regression risk). Corpus-verified: legacy never fires Tournament
        # Grounds (a land carries no commander-damage fallback), so this is
        # a genuine BREADTH gain (on-theme, not an over-fire) rather than a
        # live_only closure. CR 106.6.
        "Tournament Grounds",
        "Freya Crescent",
    ],
)
def test_voltron_matters_mana_restriction_breadth_w6(name):
    """ADR-0038 W6 endgame: the mana-restriction arm fires on a land with
    no creature body (Tournament Grounds) and stays additive on a card
    that already carried voltron_matters via another arm (Freya
    Crescent's own equip-ability restriction). CR 106.6."""
    assert ("voltron_matters", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W6 endgame — adjudicated SHEDS: legacy's bare
        # ``VOLTRON_PAYOFF_REGEX`` "equipment attached to it" word tell
        # fires on these, but neither is a build-around PAYOFF — both are
        # REMOVAL/theft effects that reference an opponent's attacking
        # creature's Equipment as a side effect of the removal, not a
        # "this deck cares about MY gear" tell. Soul Nova exiles the
        # attacking creature AND all Equipment attached to it (CR 301.5c);
        # Shackles of Treachery steals a creature and grants it a one-turn
        # "destroy attached Equipment on damage" trigger (temporary
        # theft-and-punish, CR 105.1/711). Verified this session against
        # the real Card IR: neither's Equipment-target filter carries a
        # reachable attachment-STATE predicate (phase's typed target is a
        # bare Equipment-subtype filter with no linkage to the removed/
        # stolen creature) — moot regardless, since even a linked shape
        # would be a REMOVAL target, not a payoff.
        "Soul Nova",
        "Shackles of Treachery",
    ],
)
def test_voltron_matters_sheds_removal_target_reference(name):
    """ADR-0038 W6 endgame: a REMOVAL/theft spell that references an
    opponent's attacking creature's Equipment as a side effect of the
    removal is not a voltron PAYOFF — correctly does not open
    voltron_matters. Adjudicated sheds of a legacy over-fire (CR 301.5c)."""
    assert "voltron_matters" not in _keys(name)


def test_voltron_matters_bridge_attach_count_scaling_dropped():
    """ADR-0039 W7 endgame: PROMOTED via the ``voltron_attach_count_scaling_
    dropped`` ledgered bridge (bridge_ledger.py) — Judgment Bolt / Animal
    Friend / Sage's Reverie share the SAME idiom: an Aura/Equipment
    attachment-count scaling clause ("where X is the number of Equipment
    you control", "for each Aura and Equipment attached to ~ other than
    ~", "for each Aura you control that's attached to a creature") that
    phase drops to a bare ``Fixed`` count/value with zero ``ObjectCount``/
    ``Aggregate`` operand anywhere in the tree (CR 107.3/301.5c/303.4c —
    verified this session). GRADUATION RULE: if a future phase bump lands
    the real scaling node, the bridge's ``gap`` goes False and these
    mechanism pins fail loudly — rewrite to the structural read then, the
    membership assertion stays."""
    for name in ("Judgment Bolt", "Animal Friend", "Sage's Reverie"):
        assert ("voltron_matters", "you", "") in _idents(name)


def test_voltron_matters_reads_a_gate_by_its_leaves():
    """Novice Knight: "As long as this creature is enchanted or equipped, it can
    attack as though it didn't have defender" is an Or of two checks."""
    assert ("voltron_matters", "you", "") in _idents("Novice Knight")


# invariant: the signal a ledger row gave, from the typed condition now
def test_voltron_matters_reads_a_triggers_enchanted_or_equipped_gate():
    """Warchanter Skald's "if it's enchanted or equipped", which our own parser types as
    phase types each half (Dreampod Druid's "if this creature is enchanted")."""
    idents = _idents_as_typed("Warchanter Skald", lambda _rec: None)
    assert ("voltron_matters", "you", "") in idents


def test_voltron_matters_forge_anew_free_equip():
    """Forge Anew's "pay {0} rather than pay the equip cost of the first equip
    ability you activate": through v0.118.0 a bare unlinked ``PayCost`` the
    ``forge_anew_equip_cost_paycost_unlinked`` bridge served; since phase
    v0.131.0 a static ``AlternativeKeywordCost{keyword: Equip}`` mode, which
    the voltron read of equip-cost reducers keys on (beside
    ``ReduceAbilityCost``). Bruenor Battlehammer carries the same mode and is
    served through its own ObjectCount arm."""
    assert ("voltron_matters", "you", "") in _idents("Forge Anew")
    assert ("voltron_matters", "you", "") in _idents("Bruenor Battlehammer")


# ── Batch-3 over-fire regressions (rules-lawyer adjudicated; ADR-0035) ─────────
# Three blocking crosswalk-only over-fires the Stage-2 shadow diff surfaced:
#   1. gain_control fired on GIVE-AWAY / chaos control changes (CR 110.2 / 603.10d —
#      the beneficiary is an opponent, not you).
#   2. enchantments_matter fired on a MODAL "each opponent sacrifices an enchantment"
#      edict (CR 701.21a — a player only sacrifices a permanent THEY control); the
#      sac's mode-arm player_scope was below the batch-2 unit-level edict guard's reach.
#   3. mill_makers, as a structural ``Mill``-effect port, re-introduced the three
#      phase mislabels (Bone Dancer / Scroll Rack / Soldevi Digger) ADR-0027 dropped
#      by moving mill_makers to the Scryfall ``Mill`` keyword (CR 701.17a).


@pytest.mark.parametrize(
    "name",
    [
        "Sky Swallower",  # target opponent gains control of all YOUR permanents
        "Fateful Handoff",  # an opponent gains control of that permanent (ParentTarget)
        "Rogue Skycaptain",  # an opponent gains control of it (ParentTarget)
        "Wishclaw Talisman",  # an opponent gains control of THIS artifact (SelfRef)
        "Inniaz, the Gale Force",  # each player gains control (player_scope on execute)
        "Scrambleverse",  # each player gains control (player_scope on deep sub_ability)
    ],
)
def test_gain_control_not_fired_by_giveaway(name):
    """A control change whose NEW controller is an opponent / each player is a
    give-away or chaos swap, not a you-gain payoff (CR 110.2 / 603.10d)."""
    assert "gain_control" not in _keys(name)


@pytest.mark.parametrize(
    "name",
    [
        "Mind Control",  # ChangeController enchant — the new controller is you
        "Control Magic",  # ChangeController enchant
        "Act of Treason",  # GainControl of an opponent's creature (controller-null)
        # phase mislabels "target creature that OPPONENT controls" as controller:You
        # AND the unit has an unrelated per-opponent tap loop — the give-away guard
        # must read the gain-control's OWN wrapper scope, not the sibling loop's.
        "Nihiloor",
    ],
)
def test_gain_control_youtheft_preserved(name):
    """Genuine you-take-control still fires past the give-away guard (CR 110.2)."""
    assert ("gain_control", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        "Bribery",  # search target opponent's library ... under your control
        "Acquire",
        "Telemin Performance",  # target opponent reveals until a creature card
        "Chamber of Manipulation",  # an Aura-granted activated theft
        "Wake the Dragon",  # a token's granted combat-damage theft trigger
    ],
)
def test_gain_control_reads_library_seizes_and_granted_theft(name):
    """A card put onto the battlefield under your control from an OPPONENT's
    library is a permanent you control but don't own (CR 110.2;
    ``reads.seats_opponent_library_card``); a gain-control inside a granted
    ability or trigger is read through ``iter_nested_granted_effect_concepts``.
    """
    assert ("gain_control", "you", "") in _idents(name)


def test_gain_control_library_seize_needs_an_opponents_library():
    """Animate Dead returns a creature from any graveyard under your control:
    reanimation, not a seize from an opponent's library."""
    assert "gain_control" not in _keys("Animate Dead")


def test_enchantments_matter_not_fired_by_modal_edict():
    """Baleful Beholder's mode 1 ("Each opponent sacrifices an enchantment of their
    choice") is enchantment HATE, an opponent edict — the mode-arm player_scope is
    Opponent, so neither enchantments_matter NOR sacrifice_outlets fires (CR 701.21a).
    """
    keys = _keys("Baleful Beholder")
    assert "enchantments_matter" not in keys
    assert "sacrifice_outlets" not in keys


def test_enchantments_matter_payoff_preserved():
    """A genuine your-enchantments payoff (Enlightened Tutor's Enchantment tutor)
    still fires past the modal-edict guard."""
    assert ("enchantments_matter", "you", "") in _idents("Enlightened Tutor")


@pytest.mark.parametrize(
    "name",
    [
        "Bone Dancer",  # opp-GY→battlefield REANIMATION — phase mislabels as Mill
        "Soldevi Digger",  # GY→library-bottom recycle — phase mislabels as Mill
    ],
)
def test_mill_makers_not_fired_by_phase_mislabel(name):
    """The keyword field-lookup (no Scryfall ``Mill`` keyword) drops the phase
    ``Mill``-effect mislabels the structural port re-introduced (CR 701.17a)."""
    assert "mill_makers" not in _keys(name)


# ── Batch 4 (ADR-0035 Stage 2): graveyard pair + doer cluster + copy cluster ──


def test_fight_makers_fires():
    assert ("fight_makers", "you", "") in _idents("Prey Upon")
    # Lightning Bolt is a DealDamage burn, not a Fight — must NOT fire.
    assert "fight_makers" not in _keys("Lightning Bolt")


def test_fight_makers_allowlisted_residue():
    """ADR-0038 W1 batch-4: Gimli, Mournful Avenger's third-resolution
    rider ("When this ability resolves for the third time this turn, ~
    fights up to one target creature you don't control.") lands as an
    Unimplemented effect the grammar's "fight" SIMPLE_VERB token
    re-decorates to the native "fight" concept (CR 701.12)."""
    assert ("fight_makers", "you", "") in _idents("Gimli, Mournful Avenger")


def test_fight_makers_nested_granted():
    """A fight a granted trigger or a made token's ability sets up is a fight
    link (``links.labels.fights``, ADR-0070): Cherished Hatchling's
    cast-a-Dinosaur grant ("it gains 'When this creature enters, you may have it
    fight another target creature'"), Aggressive Biomancy's token-copy
    exception clause. Mythos of Illuna's "instead" copy keeps the key by a
    bridge-ledger row; Kiora, Master of the Depths' [-8] emblem is an
    ultimate, out of the removal keys (the coordinator's G118)."""
    for name in (
        "Cherished Hatchling",
        "Aggressive Biomancy",
        "Mythos of Illuna",
    ):
        assert ("fight_makers", "you", "") in _idents(name), name
    assert "fight_makers" not in _keys("Kiora, Master of the Depths")


def test_fight_makers_whole_card_residue_no_node():
    """Tolsimir, Friend to Wolves' "that creature fights up to one target
    creature you don't control" -- the trigger's own ``execute`` is a
    bare ``GainLife``, no ``sub_ability`` chain at all, so phase drops
    the fight clause WHOLLY (no node of any kind, ADR-0038 no-residue
    class 2). ``tree_synthesis._arm_fight_makers`` relocates the legacy
    ``_FIGHT_RAW`` face-level mirror to gap-gated projection time,
    emitting the real "fight" concept."""
    assert ("fight_makers", "you", "") in _idents("Tolsimir, Friend to Wolves")


def test_goad_makers_structural_and_keyword():
    # Disrupt Decorum carries a GoadAll effect AND the Scryfall Goad keyword.
    assert ("goad_makers", "opponents", "") in _idents("Disrupt Decorum")


def test_goad_makers_single_target_force_bridge():
    """ADR-0038 W3 batch 3: ``_GOAD_STYLE_FORCE`` (CR 701.15b) lifts a
    single-target "target creature ... attacks ... if able" compulsion to
    goad_makers even when phase types it as a bare ``Unimplemented``
    clause, not a dedicated Goad effect — Alluring Siren."""
    assert ("goad_makers", "opponents", "") in _idents("Alluring Siren")


def test_goad_makers_reward_bridge():
    """ADR-0038 W3 batch 3: ``_GOAD_REWARD_REF`` (CR 701.15b's "attacks a
    player other than ..." redirect) lifts the goad REWARD/payoff idiom —
    Gahiji, Honored One rewards a creature attacking one of your
    opponents."""
    assert ("goad_makers", "opponents", "") in _idents("Gahiji, Honored One")


def test_goad_makers_granted_combo_not_forceblock():
    """ADR-0038 W3 batch 3: Boros Battleshaper's GRANTED "up to one target
    creature attacks or blocks this combat if able" (an AddStaticMode
    MustAttack+MustBlock combo) is textually indistinguishable from the
    ForceBlock idiom's "block(s) it/that <noun>" shape but carries no
    ForceBlock tag — a genuine goad_makers member, not excluded."""
    assert ("goad_makers", "opponents", "") in _idents("Boros Battleshaper")


def test_goad_makers_excludes_force_block():
    """ADR-0038 W3 batch 3 (CR 509.1c): Avalanche Tusker's "attacks,
    target creature ... blocks it this combat if able" is a dedicated
    ForceBlock provoke effect, not goad — the ForceBlock-shaped clause
    ("blocks it") must not fire goad_makers via the
    ``_GOAD_STYLE_FORCE`` text bridge."""
    assert "goad_makers" not in _keys("Avalanche Tusker")


def test_regenerate_makers_fires():
    assert ("regenerate_makers", "you", "") in _idents("River Boa")


# ADR-0038 W3 batch 2 unit 7 — the regenerate_makers GrantAbility deep-walk
# arm (CR 701.19a): a GRANTED "'{cost}: Regenerate this creature/permanent'"
# at any nesting depth — a tribal lord static (the Sliver cycle), an Aura's
# static, a spell's one-shot GenericEffect grant, a conditional static, or
# an animated land.
@pytest.mark.parametrize(
    "name",
    [
        "Clot Sliver",
        "Crypt Sliver",
        "Poultice Sliver",
        "Sedge Sliver",
        "Consecrated by Blood",
        "Molting Snakeskin",
        "Savage Silhouette",
        "Skeletal Grimace",
        "Drudge Spell",
        "Gobhobbler Rats",
        "Life Matrix",
        "Resuscitate",
        "Run Wild",
        "Skeletonize",
        "Spawning Pool",
        "Villainous Ogre",
        "Zombie Master",
    ],
)
def test_regenerate_makers_grant_ability_arm(name):
    assert ("regenerate_makers", "you", "") in _idents(name)


def test_regenerate_makers_last_resort_word_mirror():
    """Last-resort mirror (checked only when the structural arms find
    nothing), corpus-verified safe as a FALLBACK ONLY (267 of ~268
    non-"can't"-excluded commander-legal "regenerate" hits already fire
    the structural arms): a kicker-conditional ETB grant whose execute
    chain silently drops the granted-ability tail with no node at all
    (Anavolver, Degavolver), a compound "become <color>, gets +X/+Y, and
    gains <ability>" Unimplemented residue (Defiling Tears), and a
    multi-conditional static whose trailing conjunct folds into an
    Unrecognized condition-text tail (Tribal Golem). Pongify's "can't be
    regenerated" (the INVERSE — CR 701.19a note) never fires."""
    assert ("regenerate_makers", "you", "") in _idents("Anavolver")
    assert ("regenerate_makers", "you", "") in _idents("Degavolver")
    assert ("regenerate_makers", "you", "") in _idents("Defiling Tears")
    assert ("regenerate_makers", "you", "") in _idents("Tribal Golem")
    assert "regenerate_makers" not in _keys("Pongify")


@pytest.mark.parametrize(
    ("name", "scope"),
    [
        ("Gray Merchant of Asphodel", "opponents"),  # drain (player_scope on wrapper)
        ("Dark Confidant", "you"),  # self-loss upkeep
        ("Erebos, God of the Dead", "you"),  # paylife cost buys a draw
    ],
)
def test_lifeloss_makers_scope_split(name, scope):
    assert ("lifeloss_makers", scope, "") in _idents(name)


def test_lifeloss_makers_land_paylife_excluded():
    """Horizon Canopy's ``Pay 1 life: draw`` is a LAND mana-source paylife — the land
    gate excludes it (CR 118.8), so no lifeloss_makers (the painland trap)."""
    assert "lifeloss_makers" not in _keys("Horizon Canopy")


def test_lifeloss_matters_trigger_and_keyword():
    assert ("lifeloss_matters", "opponents", "") in _idents("Exquisite Blood")
    # Light Up the Stage's Spectacle condition is reminder-text only → keyword route.
    assert ("lifeloss_matters", "opponents", "") in _idents("Light Up the Stage")


@pytest.mark.parametrize(
    ("name", "ident"),
    [
        ("Diabolic Edict", ("edict_makers", "opponents", "")),  # subject TargetPlayer
        ("Grave Pact", ("edict_makers", "opponents", "")),  # player_scope on wrapper
        ("Fleshbag Marauder", ("edict_makers", "each", "")),  # player_scope All
        # "Target player loses 1 life, discards a card, then sacrifices a
        # permanent": the chained clause's subject is the target player.
        ("Undercity Plague", ("edict_makers", "opponents", "")),
        # Its ruling: "You may target players who can't sacrifice a creature."
        ("Priest of Forgotten Gods", ("edict_makers", "opponents", "")),
        # "That player or that planeswalker's controller … then sacrifices".
        ("Nicol Bolas, Planeswalker", ("edict_makers", "opponents", "")),
        # A delayed trigger watching an opponent's attackers: "they sacrifice".
        ("Davriel, Soul Broker", ("edict_makers", "opponents", "")),
        # "its controller sacrifices another land": the destroyed land's controller.
        ("Feast of Worms", ("edict_makers", "opponents", "")),
        # Its ruling: "each player counts up the number of creatures they control".
        ("Fade Away", ("edict_makers", "each", "")),
        # Its ruling: "If everyone controls the same number of lands, everyone
        # sacrifices two lands."
        ("Tectonic Hellion", ("edict_makers", "each", "")),
    ],
)
def test_edict_makers_fires(name, ident):
    assert ident in _idents(name)


@pytest.mark.parametrize(
    "name",
    ["Mycoloth", "Viscera Seer", "Vexing Devil", "Chain of Vapor"],
)
def test_edict_makers_excludes_you_sac(name):
    """A you-sac (Mycoloth — sacrificed subject controller You; Viscera Seer — a sac
    COST, never an effect; Vexing Devil's "If a player does, sacrifice ~" after an
    effect aimed at an opponent) is NOT an edict (CR 701.21a). Prowling
    Pangolin's "any player may sacrifice two creatures" is one, by the
    owner's decision of 2026-12-11 (an offer is in: ``test_links_edict_label``)."""
    assert "edict_makers" not in _keys(name)


def test_land_sacrifice_makers_fires():
    assert ("land_sacrifice_makers", "you", "") in _idents("Zuran Orb")
    # Ashnod's Altar sacrifices a CREATURE, not a land → sacrifice_outlets, not this.
    assert "land_sacrifice_makers" not in _keys("Ashnod's Altar")


# ADR-0038 W3 batch 4 (lands-and-ramp cluster): a Sacrifice cost LEAF phase
# buries where the per-ability concept walk never surfaces it. Verified CR:
# 701.21 (sacrifice), 400.7 (zone-change identity).
@pytest.mark.parametrize(
    "name",
    [
        "Soldevi Sage",  # "{T}, Sacrifice two lands:" — a Composite cost leaf
        "Cosmic Larva",  # "sacrifice this unless you sacrifice two lands" —
        # the alternative cost lives on the trigger's own unless_pay.cost
    ],
)
def test_land_sacrifice_makers_composite_and_unless_pay(name):
    assert ("land_sacrifice_makers", "you", "") in _idents(name)


def test_land_sacrifice_makers_excludes_land_dies_watcher():
    """Dingus Egg: "Whenever a land is put into a graveyard from the
    battlefield, ~ deals 2 damage to that land's controller" watches a land
    DYING by ANY means (destroy, sacrifice, or otherwise) — a payoff/punisher,
    not the actor performing a sacrifice (CR 701.21)."""
    assert "land_sacrifice_makers" not in _keys("Dingus Egg")


# ── batch-4 over-fire fixes (3 rules-lawyer-adjudicated scope gates, ADR-0035) ──
#   Fix 1: lifeloss direction reads the LoseLife RECIPIENT, not phase's trigger_scope
#     (mis-scoped to "you" for an opponent-object trigger — phase bug [P5], CR 119.3).
#   Fix 2: a triggered "that player sacrifices" upkeep edict (ScopedPlayer) scopes by
#     the trigger's turn constraint — symmetric each-player wraths → /each (CR 701.21a).
#   Fix 3: land_sacrifice_makers fires only on a SELF land-sac, excluding opponent
#     land-edicts that phase mislabels [P1]/[P3] (CR 701.21a).


@pytest.mark.parametrize(
    "name",
    [
        # phase mis-scopes trigger_scope="you" off an OPPONENT's object (bug [P5]):
        "Archfiend of the Dross",  # recipient ParentTargetController ("its controller")
        "Ashenmoor Liege",  # recipient TriggeringPlayer ("that player")
    ],
)
def test_lifeloss_makers_wrong_direction_excluded(name):
    """A drain whose LoseLife recipient is a RELATIVE/opponent player is opponent-loss,
    NOT a self-loss — it must scope /opponents, never /you (CR 119.3)."""
    idents = _idents(name)
    assert ("lifeloss_makers", "you", "") not in idents  # the wrong-direction over-fire
    assert ("lifeloss_makers", "opponents", "") in idents  # correct direction


def test_lifeloss_makers_self_loss_preserved():
    """Agent Venom's "you draw a card and lose 1 life" carries NO LoseLife recipient —
    a genuine self-loss, preserved at scope you (CR 119.3). ADR-0039 W7: this is also
    the scope_mismatch shed class's canonical member — the legacy IR's OWN regex
    mis-scopes this exact shape to /opponents (a legacy bug, not a crosswalk gap)."""
    idents = _idents("Agent Venom")
    assert ("lifeloss_makers", "you", "") in idents
    assert ("lifeloss_makers", "opponents", "") not in idents


# ── ADR-0038 W4 giants (lifeloss_makers residual grind) ────────────────────
# Verified CR: 119.3 (loss adjusts the life total), 119.4 (paying life IS a
# cost but causes that much life loss), 118.3b / 118.8 (paying life / an
# additional cost).


@pytest.mark.parametrize(
    ("name", "scope"),
    [
        # a GRANTED ability's own quoted definition carries a real LoseLife
        # leaf a top-level unit.effects/.statics scan never flattens — an
        # iter_typed_nodes deep walk of the WHOLE unit finds it either way.
        ("Caustic Tar", "opponents"),  # "Enchanted land has '{T}: Target
        # player loses 3 life.'" — GrantAbility.definition.effect
        ("Pillory of the Sleepless", "you"),  # granted self-loss upkeep
        # trigger (GrantTrigger.trigger.execute.effect)
    ],
)
def test_lifeloss_makers_granted_ability_descent(name, scope):
    assert ("lifeloss_makers", scope, "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        # a pay-life COST reachable only via a deep walk (not the top-level
        # unit.costs Composite scan): Gallowbraid's cumulative-upkeep
        # unless_pay.cost (payer=Controller); Wand of Denial's optional
        # "you may pay 2 life. If you do, ..." trigger-body PayCost effect
        # (payer=Controller).
        "Gallowbraid",
        "Wand of Denial",
    ],
)
def test_lifeloss_makers_deep_paylife_self_payer(name):
    assert ("lifeloss_makers", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        # a "unless [someone else] pays life" cost is a TAX the card imposes
        # on another player, not this card's own life payment — the payer
        # tag (ParentTargetController) is rejected by
        # _lifeloss_self_paid_cost's Controller/SelfRef/You gate.
        "Vectis Dominator",  # "unless its controller pays 2 life"
        "Killing Wave",  # "unless they pay X life" (each creature's
        # controller, not the caster)
    ],
)
def test_lifeloss_makers_excludes_non_controller_payer(name):
    assert "lifeloss_makers" not in _keys(name)


@pytest.mark.parametrize(
    ("name", "scope"),
    [
        # an Unimplemented "X loses N life [equal to ...]" residue phase's
        # own amount-ref grammar can't structure, recovered via the shared
        # clause_grammar "lose_life" token (ADR-0038 Unimplemented recovery
        # ALLOWLIST — recovery.py, no grammar growth).
        ("Final Punishment", "opponents"),
        ("Jaws of Defeat", "opponents"),
    ],
)
def test_lifeloss_makers_unimplemented_recovery(name, scope):
    assert ("lifeloss_makers", scope, "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        # a "lost life this turn" CONDITION/reference (a WATCHER — the card
        # cares whether life was lost, it doesn't itself perform the loss,
        # CR 119.3) is a lifeloss_matters payoff, never lifeloss_makers —
        # phase structures the consequence as its OWN typed node (PlaceCounter
        # here) with a condition wrapper, so it never even reaches an
        # Unimplemented residue this lane could misread.
        "Savage Gorger",
        "Rakdos, Lord of Riots",
    ],
)
def test_lifeloss_makers_excludes_lost_this_turn_condition(name):
    assert "lifeloss_makers" not in _keys(name)


# ── ADR-0038 W5b (lifeloss_makers tail grind) ───────────────────────────────
# Verified CR: 119.3 (life loss / who loses), 119.4 (paying life IS a cost),
# 118.8 (an additional cost), 614 (replacement effects).


@pytest.mark.parametrize(
    ("name", "scope"),
    [
        # a GRANTED activated ability's OWN cost pays life — a shape a flat
        # top-level unit.costs/unit.effects scan never reaches (the grant
        # IS the only role=static concept at this unit's surface; the
        # granted ability's own cost/effect live a level deeper, inside
        # GrantAbility.definition). Mirrors the OLD-IR life_payment marker's
        # unconditional-you convention.
        ("Underworld Connections", "you"),  # "{T}, Pay 1 life: Draw a
        # card." granted to the enchanted land
        ("Hibernation Sliver", "you"),  # "Pay 2 life: Return this
        # permanent to its owner's hand." granted to all Slivers
    ],
)
def test_lifeloss_makers_granted_ability_paylife(name, scope):
    assert ("lifeloss_makers", scope, "") in _idents(name)


def test_lifeloss_makers_granted_ability_paylife_excludes_ramp():
    """Lithoform Blight grants the enchanted land TWO abilities — a plain
    "{T}: Add {C}" and a painland "{T}, Pay 1 life: Add one mana of any
    color." Both map to the ``ramp`` concept, so the granted-paylife arm's
    LOCAL non-ramp check (reading the SAME GrantAbility.definition's own
    effect, not the whole unit) correctly excludes it — the painland trap
    (CR 118.8), same principle as the top-level Horizon Canopy exclusion."""
    assert "lifeloss_makers" not in _keys("Lithoform Blight")


@pytest.mark.parametrize(
    "name",
    [
        # a paylife ``unless_pay`` nested in a GRANTED trigger — the
        # wrapper IS found by the existing deep walk (payer=Controller,
        # PayLife in its cost), but the OLD non-ramp gate read only
        # unit.effects (empty for a STATIC-origin unit whose only role=
        # static concept is the grant itself); the granted payoff
        # (Sacrifice / ChangeZone) is reachable only by walking INTO the
        # grant, so the gate now scans the WHOLE unit's EFFECT_CONCEPTS
        # tags instead of just its top-level unit.effects.
        "Vile Consumption",  # "sacrifice this creature unless you pay 1
        # life" granted to all creatures
        "Morgul-Knife Wound",  # "exile this creature unless you pay 2
        # life" granted to the enchanted creature
    ],
)
def test_lifeloss_makers_granted_unless_pay_non_ramp_gate(name):
    assert ("lifeloss_makers", "you", "") in _idents(name)


def test_lifeloss_makers_withercrown_membership():
    """Withercrown's granted trigger ("you lose 1 life unless you sacrifice this
    creature"), which our parser reads (the rule ``unless-a-player-does``): a loss
    makes no payoff of a step, which an added upkeep would only repeat."""
    idents = _idents_as_typed("Withercrown", lambda _rec: None)
    assert ("lifeloss_makers", "you", "") in idents
    assert ("upkeep_triggers", "you", "") not in idents


@pytest.mark.parametrize(
    ("name", "scope"),
    [
        # phase degrades a CONDITION- or optional-"you may have"-wrapped
        # "each opponent loses N life" to a completely uninformative Typed
        # recipient filter (controller=None, no properties, no
        # type_filters) — the SAME shared _scope_from_player_node Typed
        # branch that correctly returns "each" for every OTHER caller
        # would misread this specific narrow shape as "each" too. The lane
        # distrusts an "each" read backed by this exact shape
        # (lifeloss_recipient_is_degraded_typed) and falls through to its
        # own text-based disambiguation, which correctly resolves
        # "opponents" from the raw "each opponent" text.
        ("Baba Lysaga, Night Witch", "opponents"),
        ("Vohar, Vodalian Desecrator", "opponents"),
        ("Faerie Tauntings", "opponents"),
    ],
)
def test_lifeloss_makers_degraded_typed_each_opponent(name, scope):
    idents = _idents(name)
    assert ("lifeloss_makers", scope, "") in idents
    assert ("lifeloss_makers", "each", "") not in idents


# ── ADR-0039 W7 (lifeloss_makers landfall) ──────────────────────────────────
# Verified CR: 118.7f (Phyrexian mana reduces generic), 118.8 (additional
# cost / painland exclusion), 118.9 (alternative cost), 119.3 (life loss),
# 119.4 (paying life IS a cost), 601.2b (announcing alt/additional costs),
# 603.2 (a trigger condition/event is not the ability's own effect), 603.4
# (intervening "if" clause), 700.2 (modal ability), 702.1 (keyword
# abilities), 702.21a (Ward — the TARGETING player pays, never the
# controller), 303.4c/702.5a (Aura enchant — "its controller" in a token's
# own granted text refers to the ENCHANTED permanent's controller).
#
# Three root-level cost surfaces the flat per-ability walk never reached
# (b) a spell's own ``additional_cost`` PayLife leaf (had no EFFECT_CONCEPTS
# entry, silently dropped by the OTHER filter — Toxic Deluge's "pay X
# life"); (c) an ``casting_options`` ALTERNATIVE cost, a field NO reader
# touched at all (Force of Will's "rather than pay this spell's mana
# cost"); (d) a KEYWORD's own cost payload (Deep Analysis's "Flashback—
# {1}{U}, Pay 3 life.") — see _spell_additional_cost_concepts /
# _spell_alt_cost_concepts / _keyword_cost_concepts
# (crosswalk.py).
@pytest.mark.parametrize(
    ("name", "scope"),
    [
        ("Toxic Deluge", "you"),  # additional_cost PayLife leaf
        ("Force of Will", "you"),  # casting_options AlternativeCost
        ("Snuff Out", "you"),  # casting_options AlternativeCost
        ("Deep Analysis", "you"),  # keyword Flashback PayLife
    ],
)
def test_lifeloss_makers_root_cost_surfaces(name, scope):
    assert ("lifeloss_makers", scope, "") in _idents(name)


def test_lifeloss_makers_ward_excluded():
    """Nine-Fingers Keene's "Ward—Pay 9 life" pays life, but the payer is
    whoever TARGETS the permanent (CR 702.21a: "...counter it unless THAT
    PLAYER pays"), never this card's own controller — the keyword-cost
    reader excludes the Ward variant outright even though phase tags its
    payload the SAME "PayLife" discriminator string as every
    controller-paid variant."""
    assert "lifeloss_makers" not in _keys("Nine-Fingers Keene")


def test_lifeloss_makers_spell_carrier_ramp_gate_exempt():
    """Phyrexian Scuta's "Kicker—Pay 3 life" carrier unit has NO effects
    field of its own (the "+1/+1 counters" payoff lives in a SEPARATE
    replacement) — the painland trap (CR 118.8) is inherently a
    PERMANENT's own activated ability, never a Spell-kind unit's casting
    cost, so the non-ramp gate is exempted for Spell-kind units outright
    rather than wrongly excluding a cost-only carrier."""
    assert ("lifeloss_makers", "you", "") in _idents("Phyrexian Scuta")


def test_lifeloss_makers_paylife_as_colored_mana():
    """K'rrik, Son of Yawgmoth's "For each {B} in a cost, you may pay 2
    life rather than pay that mana." (CR 118.9/107.4f) carries no
    payer/cost field ``cost_has_paylife`` can read — a bespoke
    PayLifeAsColoredMana static mode."""
    assert ("lifeloss_makers", "you", "") in _idents("K'rrik, Son of Yawgmoth")


def test_lifeloss_makers_defiler_cost_reduction():
    """Defiler of Faith's "As an additional cost to cast white permanent
    spells, you may pay 2 life..." (CR 118.9-adjacent) is a bespoke typed
    static (S_DefilerCostReduction) distinct from the generic PayLife cost
    tag."""
    assert ("lifeloss_makers", "you", "") in _idents("Defiler of Faith")


@pytest.mark.parametrize(
    "name",
    [
        "Degavolver",  # kicker-conditional granted "Pay 3 life: Regenerate"
        "Anavolver",  # same APC "Volver" cycle idiom
    ],
)
def test_lifeloss_makers_degavolver_kicked_grant(name):
    """The granted "Pay N life: <ability>" half of a kicked replacement: since
    phase v0.131.0 a ``GenericEffect`` static carrying a ``GrantAbility`` whose
    activated ability costs ``PayLife`` (it was dropped whole before, served by
    the retired ``degavolver_kicker_paylife_regen`` bridge)."""
    assert ("lifeloss_makers", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        "Timeline Culler",  # Warp—{B}, Pay 2 life.
        "Tenacious Underdog",  # Blitz—{2}{B}{B}, Pay 2 life.
        "Zombie Cutthroat",  # Morph—Pay 5 life.
    ],
)
# invariant: the retired bridge gave the three the same signal
def test_lifeloss_makers_reads_life_in_a_keywords_cost(name):
    """MEMBERSHIP pins: a keyword's own cost names the life, as a typed ``PayLife``:
    phase's for blitz and morph, our own parser's for warp (no ledger row)."""
    idents = _idents_as_typed(name, lambda _rec: None)
    assert ("lifeloss_makers", "you", "") in idents


def test_lifeloss_makers_night_shift_bridge_membership():
    """MEMBERSHIP pin: the night_shift_optional_paylife_dieroll ledgered
    bridge — "After you roll a die, you may pay 1 life. If you do, ..."
    parks as Unimplemented(name='unknown'), a token the clause grammar
    doesn't recognize yet."""
    assert ("lifeloss_makers", "you", "") in _idents("Night Shift of the Living Dead")


def test_lifeloss_makers_zuko_bridge_membership():
    """MEMBERSHIP pin: the zuko_modal_unconditional_paylife ledgered bridge
    — a modal ability's shared "and you lose N life" cost/effect (CR
    700.2) is dropped wholesale (a bare GenericEffect placeholder, no
    LoseLife/PayLife anywhere)."""
    assert ("lifeloss_makers", "you", "") in _idents("Zuko, Conflicted")


# ── ADR-0039 W7 shed classes (landfall — live_only == exactly these) ───────
@pytest.mark.parametrize(
    "name",
    [
        "Night's Whisper",  # "You draw two cards and lose 2 life."
        "Vraska, Betrayal's Sting",  # Compleated [0]: "You draw a card and lose 1 life."
        "Kain, Traitorous Dragoon",  # "...you draw ..., ... then lose that much life."
    ],
)
def test_lifeloss_makers_scope_mismatch_shed(name):
    """scope_mismatch shed class (CR 119.3/603.2, ~51 corpus cards): a
    self-loss LoseLife node with NO recipient field — the legacy IR's OWN
    regex mis-scopes it to /opponents; the structural read correctly stays
    /you (the Agent Venom precedent, Stage 2 batch 4 / commit a8a1bea0).
    NOT a crosswalk gap — the legacy fire is the bug."""
    idents = _idents(name)
    assert ("lifeloss_makers", "you", "") in idents
    assert ("lifeloss_makers", "opponents", "") not in idents


@pytest.mark.parametrize(
    "name",
    [
        "Savage Gorger",  # "if an opponent lost life this turn, put a +1/+1 counter"
        "Rakdos, Lord of Riots",  # casting restriction + cost reduction referencing loss
        "Abigale, Eloquent First-Year",  # unrelated "loses all abilities" (legacy word-match over-fire)
        "Davros, Dalek Creator",  # "if an opponent lost 3 or more life this turn, create..."
    ],
)
def test_lifeloss_makers_condition_reference_shed(name):
    """condition_reference shed class (CR 603.4 intervening "if" / CR
    603.2, ~46 corpus cards): "if/when X lost life this turn" is a
    triggering CONDITION scaling a DIFFERENT effect, never the card's own
    life-loss action — the legacy IR's bare "loses...life" regex fires
    regardless of clause role (Savage Gorger precedent)."""
    assert "lifeloss_makers" not in _keys(name)


@pytest.mark.parametrize("name", ["Wax-Wane Witness", "Moonstone Harbinger"])
def test_lifeloss_makers_lifechanged_watcher_shed(name):
    """LifeChanged watcher shed class (CR 603.2, 2 corpus cards): "Whenever
    you gain OR lose life during your turn, ~ gets +1/+0" is a WATCHER
    trigger observing an external life-change event (mode='LifeChanged')
    — its own effect is Pump, never LoseLife. The legacy IR's bare text
    match fires regardless; the structural read correctly finds no
    LoseLife node to attribute to this card's own action."""
    assert "lifeloss_makers" not in _keys(name)


def test_lifeloss_makers_ramp_exclusion_channel_face():
    """ramp_exclusion shed class (CR 118.8, 2 corpus cards alongside the
    existing Lithoform Blight pin): Yavimaya Bloomsage // Channel's
    "Channel" face — "any time you could activate a mana ability, you may
    pay 1 life. If you do, add {C}." — is itself a mana ability (a
    painland shape), excluded by the same non-ramp gate that protects
    Horizon Canopy."""
    assert "lifeloss_makers" not in _keys(
        "Yavimaya Bloomsage // Channel", face="Channel"
    )


def test_lifeloss_makers_scriv_token_attach_opponent_bleed_excluded():
    """Scriv, the Obligator's Contract token quotes a GRANTED ability
    ("...Otherwise, its controller loses 2 life.") whose "its controller"
    means the ENCHANTED permanent's controller (an OPPONENT — the token
    always attaches to "target creature an opponent controls", CR
    303.4c/702.5a) — but phase's own parse flattens the quoted clause onto
    Scriv's OWN trigger as a target-less ``LoseLife`` SequentialSibling of
    the Token-creation effect (the SequentialSibling raw-bleed family,
    mtg-utils/GLOSSARY.md). The ordinary self-loss default would
    misattribute this to Scriv's controller; ``_token_attach_opponent_
    bleed_ids`` distrusts this exact shape (Token + target-less-LoseLife-
    sibling + ``attach_to.controller == "Opponent"``, corpus-verified
    singleton) instead. Since phase v0.118.0 the quote is typed where it
    belongs — a ``GrantTrigger`` on the token (``affected: LastCreated``) — so
    the loss reads as the enchanted creature's controller's: an opponent's."""
    idents = {(k, s) for k, s, _su in _idents("Scriv, the Obligator")}
    assert ("lifeloss_makers", "you") not in idents
    assert ("lifeloss_makers", "opponents") in idents


@pytest.mark.parametrize("name", ["Braids, Cabal Minion", "Smokestack"])
def test_edict_makers_symmetric_upkeep_scoped_each(name):
    """A triggered "at the beginning of each player's upkeep, that player sacrifices"
    edict (ScopedPlayer, no turn constraint) is SYMMETRIC — it hits YOU too, so it
    scopes /each, NOT the /opponents over-fire (CR 701.21a), matching the live lane."""
    idents = _idents(name)
    assert ("edict_makers", "opponents", "") not in idents  # the scope over-fire
    assert ("edict_makers", "each", "") in idents


def test_edict_makers_opponent_upkeep_scoped_opponents():
    """Sheoldred's "each opponent's upkeep, that player sacrifices" (ScopedPlayer +
    OnlyDuringOpponentsTurn) stays a real opponent edict — /opponents (CR 701.21a)."""
    assert ("edict_makers", "opponents", "") in _idents("Sheoldred, Whispering One")


@pytest.mark.parametrize("name", ["Smallpox", "Death Cloud"])
def test_edict_makers_symmetric_wrath_preserved(name):
    """A symmetric "each player sacrifices a creature" wrath (player_scope All) keeps
    firing /each — the genuine improvement (CR 701.21a)."""
    assert ("edict_makers", "each", "") in _idents(name)


# ── b3 recall (ADR-0034): trigger-wrapped forced-choice edicts the direct
#    opp/each arm missed — DefendingPlayer (Annihilator) and
#    ParentTargetController ("that permanent's controller sacrifices …").


@pytest.mark.parametrize(
    ("name", "scope"),
    [
        # Annihilator N — DefendingPlayer sacrifices N permanents of their choice
        # (CR 702.85a), a forced player-choice sac → /opponents.
        ("Breaker of Creation", "opponents"),
        # "Whenever a creature dies, that creature's controller sacrifices a land
        # of their choice" — ParentTargetController, symmetric → /each.
        ("Burning Sands", "each"),
    ],
)
def test_edict_makers_trigger_wrapped_forced_actor(name, scope):
    """A trigger-wrapped edict whose forced actor is the DefendingPlayer
    (Annihilator) or the ParentTargetController ("that … controller
    sacrifices") is a real player-choice sacrifice (CR 701.21a), scoped to
    match the live IR lane."""
    assert ("edict_makers", scope, "") in _idents(name)


def test_edict_makers_excludes_optional_bounce_downside():
    """Chain of Vapor's activated "that permanent's controller MAY sacrifice a
    land" is an OPTIONAL bounce rider, not a forced edict — the trigger-origin
    gate on ParentTargetController keeps it silent (CR 701.21a)."""
    assert "edict_makers" not in _keys("Chain of Vapor")


@pytest.mark.parametrize(
    "name",
    [
        "Yawning Fissure",  # [P1] "each opponent sacrifices a land" (filt You, scope Opp)
        "Din of the Fireherd",  # [P3] chained land sac after "target opponent ..."
    ],
)
def test_land_sacrifice_makers_excludes_opponent_land_edict(name):
    """An opponent land-EDICT (land destruction) is NOT a self land-sac engine — the
    lane reads the surrounding opponent scope past phase's [P1]/[P3] direction
    mislabels and excludes it (CR 701.21a)."""
    assert "land_sacrifice_makers" not in _keys(name)


@pytest.mark.parametrize(
    ("name", "scope"),
    [
        ("Zuran Orb", "you"),  # "Sacrifice a land:" — a you-sac cost
        # "each player ... sacrifices a land" — symmetric, you sac too: the
        # each scope (Phase B copy_lifeloss, 2026-10-20)
        ("Smallpox", "each"),
        ("Death Cloud", "each"),  # symmetric X-land sac
    ],
)
def test_land_sacrifice_makers_self_and_symmetric_preserved(name, scope):
    """A self / symmetric land sacrifice (you sac your own lands) still fires
    (CR 701.21 / 305.6)."""
    assert ("land_sacrifice_makers", scope, "") in _idents(name)


# ── ADR-0039 W7: landfall promotion (two pre-W6 accessor fixes + adjudicated
#    shed classes, PROMOTED — live_only == exactly the sheds below) ────────────


def test_land_sacrifice_makers_attack_requirement_accessor():
    """Exalted Dragon: "~ can't attack unless you sacrifice a land." (CR
    508.1d) — a sacrifice cost attached to an ATTACK REQUIREMENT, not a
    ``cost``/``unless_pay`` field the bare cost-leaf walks read; phase parks
    the clause as a ``CantAttack`` static's own condition-fallback text."""
    assert ("land_sacrifice_makers", "you", "") in _idents("Exalted Dragon")


def test_land_sacrifice_makers_granted_unless_pay():
    """Custody Battle's Aura grants "At the beginning of your upkeep, target
    opponent gains control of ~ unless you sacrifice a land." — the
    ``unless_pay`` alternative cost lives on the GRANTED trigger's own
    definition, one level deeper than the card's own top-level
    ``unit.node.unless_pay`` (CR 601.2h / 701.21)."""
    assert ("land_sacrifice_makers", "you", "") in _idents("Custody Battle")


def test_land_sacrifice_makers_epicenter_per_clause():
    """Epicenter: "Target player sacrifices a land of their choice.
    Threshold — Each player sacrifices all lands they control instead if
    there are seven or more cards in your graveyard." The un-thresholded
    body is opponent-directed (TargetPlayer, excluded); its CR 614.1
    ConditionInstead REPLACEMENT body is symmetric (ScopedPlayer/All — you
    sac too) and must NOT inherit the superseded sibling's opponent
    direction across the replacement boundary."""
    # The symmetric body's scope is each (Phase B copy_lifeloss, 2026-10-20).
    assert ("land_sacrifice_makers", "each", "") in _idents("Epicenter")


@pytest.mark.parametrize(
    "name",
    [
        "Akki Raider",  # "whenever a land is put into a graveyard..." — same
        "Centaur Vinecrasher",  # land-dies watcher, no controller restriction
    ],
)
def test_land_sacrifice_makers_excludes_land_dies_watcher_more(name):
    """The SAME Dingus Egg over-fire class (CR 701.21/400.7): a land-DYING
    watcher with no "you control" restriction is a payoff/punisher, not the
    actor performing the sacrifice."""
    assert "land_sacrifice_makers" not in _keys(name)


def test_land_sacrifice_makers_excludes_payoff_wording():
    """Scouring Swarm: "Whenever you sacrifice a land, create..." is the
    PAYOFF side of the sac (``land_sacrifice_matters``), not the engine
    performing it — legacy's regex synthesis over-fires on the "whenever you
    sacrifice a land" substring regardless of trigger-vs-cost position (CR
    701.21)."""
    assert "land_sacrifice_makers" not in _keys("Scouring Swarm")


def test_land_sacrifice_makers_excludes_mixed_subject():
    """Larval Scoutlander: "you may sacrifice a land or Lander" is a MIXED
    subject (``sacrifice_outlets`` territory per this lane's own docstring),
    not a Land-only self engine — legacy's regex synthesis matches the
    "sacrifice a land" substring inside the composite phrase regardless of
    the true ``Or[Land, Lander]`` subject (CR 701.21a)."""
    assert "land_sacrifice_makers" not in _keys("Larval Scoutlander")
    assert ("sacrifice_outlets", "you", "") in _idents("Larval Scoutlander")


@pytest.mark.parametrize(
    ("name", "ident"),
    [
        ("Bile Blight", ("debuff_makers", "any", "")),  # negative Pump
        ("Black Sun's Zenith", ("debuff_makers", "any", "")),  # M1M1 on all creatures
        ("Humility", ("debuff_makers", "you", "")),  # mass base-toughness set ≤2
    ],
)
def test_debuff_makers_anchors(name, ident):
    assert ident in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        "Bile Blight",  # -3/-3 until end of turn
        "Dead Weight",  # a static -2/-2 Aura
        "Black Sun's Zenith",  # -1/-1 counters
        "Animate Dead",  # -1/-0 on the creature it returns
        "Chant of the Skifsang",  # -13/-0
    ],
)
def test_debuff_makers_holds_power_only_shrinks(name):
    """Every card here fires ``debuff_makers``, a power-only shrink included;
    the ``removal`` preset reads a targeted shrink to toughness 0 off the links
    instead (``links.labels.shrinks``: ``test_removal_preset_toughness_arm``)."""
    assert "debuff_makers" in _keys(name)


@pytest.mark.parametrize("name", ["Darksteel Mutation", "Glorious Anthem"])
def test_debuff_makers_excludes_single_aura_and_buff(name):
    """A single-Aura shrink (Darksteel Mutation — affected carries ``EnchantedBy``) is
    a neutralize, not a mass -1/-1 enabler; a positive anthem (Glorious Anthem) is a
    buff. Neither fires debuff_makers (CR 613.4c / checklist #6)."""
    assert "debuff_makers" not in _keys(name)


def test_lure_makers_fires():
    assert ("lure_makers", "you", "") in _idents("Lure")
    # Academic Dispute's single-target ForceBlock is a provoke-style effect, not the
    # all-creatures-must-block lure mode — must NOT fire.
    assert "lure_makers" not in _keys("Academic Dispute")


def test_lure_makers_must_be_blocked_idiom():
    """ADR-0038 W3 batch 3 (CR 509.1c/h): the "must be blocked ... if
    able" bucket-B idiom (``_LURE_MUST``, imported single-source from
    project.py's own card-level marker recovery) — Canopy Stalker's
    intrinsic "This creature must be blocked if able" phase drops to a
    bare Unimplemented clause."""
    assert ("lure_makers", "you", "") in _idents("Canopy Stalker")


def test_lure_makers_able_to_block_idiom():
    """ADR-0038 W3 batch 3 (CR 509.1c/h): the "able to block ... do so"
    bucket-B idiom (``_LURE_ABLE``) — Talruum Piper's "All creatures with
    flying able to block this creature do so."."""
    assert ("lure_makers", "you", "") in _idents("Talruum Piper")


def test_lure_makers_fires_on_the_lead_text_only_face_tree():
    """Destined // Lead — the Aftermath back half "Lead" has NO phase record
    (phase never emits aftermath second halves), so production coverage comes
    from the W2c text-only face tree ``trees_for`` synthesizes off the bulk
    face (task #76). This was the single card that blocked lure_makers'
    promotion in W3 batch 3: the wave's measurement harness predated
    ``trees_for`` and never saw the synthesized face. Reconstruct the tree
    via the production constructor and assert the ``_LURE_ABLE`` idiom reads
    it — "all creatures able to block ... do so" is a blocking requirement
    (CR 509.1c: "effects that say a creature must block")."""
    tree = _text_only_face_tree("Destined // Lead", "Lead")
    assert tree is not None
    assert tree.units == ()  # zero typed substrate — text idioms only
    idents = {
        (s.key, s.scope, s.subject)
        for s in extract_crosswalk_signals(as_signal_tree(tree), keywords=frozenset())
    }
    assert ("lure_makers", "you", "") in idents


def test_copy_permanent_and_clone():
    # Crystalline Resonance copies a Permanent → copy_permanent + clone_makers.
    idents = _idents("Crystalline Resonance")
    assert ("copy_permanent", "you", "") in idents
    assert ("clone_makers", "you", "") in idents


@pytest.mark.parametrize("name", ["Clone", "Spark Double"])
def test_clone_makers_fires(name):
    assert ("clone_makers", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 3 (CR 707.2) — a BecomeCopy back-reference target
        # recovered via THIS SAME unit's other concept's own structured subject
        # words: Dimir Doppelganger's Exile-target Creature filter
        # (``ParentTarget``); Brudiclad's created-token types (a bare
        # ``ParentTarget`` whose sibling ``make_token`` carries the type);
        # Curie's exiled-artifact-creature cost (``TrackedSet``, recovered via
        # the clause's own "copy of <type>" text since the top-level Composite
        # cost carries no top-level filter).
        "Dimir Doppelganger",
        "Brudiclad, Telchor Engineer",
        "Curie, Emergent Intelligence",
        # The clause's own "copy of <type>" text (Cytoshape's sibling "choose a
        # nonlegendary creature" clause carries no filter at all, but the
        # BecomeCopy's OWN unit description literally says "copy of that
        # CREATURE").
        "Cytoshape",
        # The trigger's OWN watched-object filter, read via
        # :func:`~mtg_utils._card_ir.crosswalk.trigger_subject` when the copy has
        # no sibling EFFECT to borrow from (Sarkhan's "a Dragon you control
        # enters" trigger).
        "Sarkhan, Soul Aflame",
        # A sibling STRUCTURED filter takes priority over the whole-unit "copy
        # of <type>" text scan — Dermotaxi's tap-cost Creature filter recovers
        # the RIGHT answer where the text scan would find the WRONG one (the
        # "except it's a Vehicle artifact in addition to its other types" rider
        # falls inside the text-scan's 60-char window and would misclassify the
        # copy as Artifact).
        "Dermotaxi",
        # A core-type word literally named in a sibling's own raw clause text
        # (Kaya's Unimplemented "choose a CREATURE CARD from among them" — no
        # structured filter, no "copy of <type>" text, only the sibling's own
        # raw wording).
        "Kaya, Spirits' Justice",
        # A core-type word ANYWHERE in this SAME unit's own description, when
        # the qualifier PRECEDES "copy of" instead of following it (Vesuvan
        # Drifter's "If you reveal a CREATURE card this way, ~ becomes a copy
        # of THAT CARD").
        "Vesuvan Drifter",
        # A BecomeCopy BURIED inside a granted ability's own quoted definition
        # (Shameless Charlatan — "Commander creatures you own have '{2}{U}:
        # This creature becomes a copy of another target creature.'"), reached
        # by descending the unit's own ``GrantAbility`` static concept.
        "Shameless Charlatan",
        # A bare "Card" sibling filter (no permanent-type info) is excluded so
        # a LATER, more specific tier gets a chance — Lazav, Familiar
        # Stranger's "exile A CARD from a graveyard" sibling would otherwise
        # mask the unit description's own "If a CREATURE card was exiled".
        "Lazav, Familiar Stranger",
        # The true last resort: a core-type word ANYWHERE in the whole-card
        # oracle, reached only when every unit-scoped tier fails (Volatile
        # Chimera — the "creature cards you drafted" qualifier lives on a
        # WHOLLY SEPARATE deckbuilding ability, cross-unit). Safe because it is
        # gated behind a real structural ``BecomeCopy`` node already existing.
        "Volatile Chimera",
    ],
)
def test_clone_makers_backref_recovery_arms(name):
    assert ("clone_makers", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 4 (CR 707.2 general copy-effect rule / CR 707.5
        # "enters ... as a copy" become-a-copy-as-it-enters rule): all five are
        # phase static-parser failures that emit NO ``BecomeCopy`` node at
        # all — a ``Static pattern matched but line failed static parser``
        # or bare ``unknown`` Unimplemented clause, never a mis-typed node
        # ``_clone_copied_words`` could descend into. The bucket-B
        # ``_clone_text_idiom`` per-clause text scan (:func:`_copy_clone`'s
        # last-resort fallback) reads the idiom straight off the reminder-
        # stripped face oracle.
        "Vesuvan Shapeshifter",
        "Shapeshifter's Marrow",
        "Essence of the Wild",
        "Metamorphic Alteration",
        "The Fourteenth Doctor",
        # Blade of Shared Souls (CR 707.2): "you may have that creature
        # become a copy of another target creature you control" phase-parses
        # as an ``Unimplemented`` clause (``name='have'``) — same bucket-B
        # class as the five above; corpus re-measure (2026-07) confirms 0
        # genuine clone_makers members lost, so this card is no longer a
        # deferred parser gap.
        "Blade of Shared Souls",
        # Ludevic, Necrogenius's TRANSFORM back face: "As this creature
        # transforms into Olag, Ludevic's Hubris, it becomes a copy of a
        # creature card exiled with it..." has no BecomeCopy node ANYWHERE
        # on the back face (a bare ``unknown`` Unimplemented Spell-kind
        # ability, not even a static) — the text idiom is the only signal.
        "Olag, Ludevic's Hubris",
    ],
)
def test_clone_makers_text_idiom_bridge(name):
    assert ("clone_makers", "you", "") in _idents(name)


def test_clone_makers_text_idiom_beyond_legacy_gain():
    """Dinosaur Headdress (Paleontologist's Pick-Axe's craft-transform back
    face): "Equipped creature is a copy of the last chosen card" is a
    genuine CR 707.2 clone effect the legacy regex-mirror never covered
    either (corpus-verified 2026-07: legacy ``old_ir_for`` also misses this
    card) — an adjudicated crosswalk-only GAIN via the same text-idiom
    bridge, not an over-fire class."""
    assert ("clone_makers", "you", "") in _idents("Dinosaur Headdress")


@pytest.mark.parametrize("name", ["Twincast", "Mirror Match"])
def test_clone_makers_excludes_spell_and_token_copy(name):
    """A spell-copy (Twincast) and a token-copy (Mirror Match — a
    ``CopyTokenBlockingAttacker``) are NOT creature clones (Dan's clone-vs-token-copy
    boundary, CR 707.1)."""
    assert "clone_makers" not in _keys(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 4 — the text-idiom bridge's per-CLAUSE exclusion
        # gates (boundary lesson (iii)): "create a TOKEN that's a copy of ~"
        # is the token_copy_makers structural surface (``CopyTokenOf``), a
        # different lane entirely, and must NOT also fire clone_makers.
        "Dance of Many",
        "Splitting Slime",
        "Dual Nature",
        "Theoretical Duplication",
        # Echoing Deeps copies a LAND card, not a Permanent/Creature — the
        # idiom's "land card" per-clause exclusion (legacy agrees this
        # isn't clone_makers).
        "Echoing Deeps",
    ],
)
def test_clone_makers_text_idiom_excludes_token_and_land_copy(name):
    assert "clone_makers" not in _keys(name)


@pytest.mark.parametrize(
    "name",
    ["Cackling Counterpart", "Trostani, Selesnya's Voice", "Mirror Match"],
)
def test_token_copy_makers_fires(name):
    assert ("token_copy_makers", "you", "") in _idents(name)


def test_token_copy_makers_excludes_selfref_self_copy():
    """Adorned Pouncer's Eternalize self-copy is a ``CopyTokenOf`` with a ``SelfRef``
    target (a copy of THIS card, not a copy-others payoff) — must NOT fire the
    copy-others ident (CR 707); it carries the page-only ``self`` subject instead."""
    idents = _idents("Adorned Pouncer")
    assert ("token_copy_makers", "you", "") not in idents
    assert ("token_copy_makers", "you", "self") in idents


def test_connive_makers_fires():
    assert ("connive_makers", "you", "") in _idents("Hypnotic Grifter")


def test_explore_makers_structural_only_excludes_payoff():
    assert ("explore_makers", "you", "") in _idents("Merfolk Branchwalker")
    # Wildgrowth Walker is an explore PAYOFF ("whenever a creature you control
    # explores") with NO Explore effect — only a watch-trigger. Read structurally, it
    # must NOT fire, even though its Scryfall keyword array carries "Explore" (the
    # keyword field-lookup would over-fire — CR 701.44a).
    assert "explore_makers" not in _keys("Wildgrowth Walker")


def test_suspect_makers_fires():
    assert ("suspect_makers", "you", "") in _idents("Nelly Borca, Impulsive Accuser")


@pytest.mark.parametrize("name", ["Coastal Piracy", "Bident of Thassa"])
def test_combat_damage_to_opp_fires(name):
    assert ("combat_damage_to_opp", "opponents", "") in _idents(name)


def test_combat_damage_to_opp_excludes_damage_to_you():
    """Contested War Zone triggers on combat damage dealt to YOU (``valid_target:
    Controller``) — a defensive trigger, not the aggressive lane (CR 510.1c)."""
    assert "combat_damage_to_opp" not in _keys("Contested War Zone")


def test_graveyard_makers_structural_and_keyword():
    # Reanimate: a ChangeZone (Graveyard, Battlefield), scope you (the recursion
    # target carries no controller — the self-graveyard default, NOT opponents).
    assert ("graveyard_makers", "you", "") in _idents("Reanimate")
    # Faithless Looting: the Flashback keyword field-lookup.
    assert ("graveyard_makers", "you", "") in _idents("Faithless Looting")
    # Stitcher's Supplier: a Mill effect with destination Graveyard (self-mill).
    assert ("graveyard_makers", "you", "") in _idents("Stitcher's Supplier")


@pytest.mark.parametrize("name", ["Scroll Rack", "Banisher Priest"])
def test_graveyard_makers_excludes_mislabels(name):
    """A library↔hand swap phase MISLABELS as ``Mill`` with destination=Hand (Scroll
    Rack) and an exile-return reanimate has origin=Exile (Banisher Priest) — neither is
    a graveyard interaction (CR 701.17a / 603.6e); the dest/origin reads exclude them.
    """
    assert "graveyard_makers" not in _keys(name)


def test_graveyard_matters_keyword():
    # Stinkweed Imp carries the Dredge keyword → graveyard_matters.
    assert ("graveyard_matters", "you", "") in _idents("Stinkweed Imp")


def test_graveyard_makers_enchant_reanimation_grantability():
    """Necromancy's reanimation clause is dropped ENTIRELY from the effect
    chain (unlike Animate Dead/Dance of the Dead, whose own printed "enchant
    creature card in a graveyard" restriction lets phase parse a direct
    ``ChangeZone``) — the only surviving trace is the ``GrantAbility``
    STATIC whose granted ``Unimplemented`` definition carries the CR 303.4h
    "put onto the battlefield with ~" reminder text verbatim (task
    #np_gyfam)."""
    assert ("graveyard_makers", "you", "") in _idents("Necromancy")


@pytest.mark.parametrize("name", ["All Suns' Dawn", "Rogues' Gallery"])
def test_graveyard_makers_for_each_color_recursion(name):
    """A for-each-color loop's "return up to one target card of that color
    from your graveyard to your hand" drops entirely to an Unimplemented
    node — the clause-grammar's ``graveyard_return`` token recovers it
    (task #np_gyfam), distinct from the generic ``bounce`` token a
    battlefield "return target creature to its owner's hand" would hit."""
    assert ("graveyard_makers", "you", "") in _idents(name)


def test_graveyard_makers_travel_through_caradhras_mines_branch_only():
    """Travel Through Caradhras's council's-dilemma vote: the Mines-of-Moria
    branch's "For each Mines of Moria vote, return a card from your
    graveyard to your hand" recovers via ``graveyard_return`` (task
    #np_gyfam); the SEPARATE Redhorn Pass branch (search a basic land,
    put it onto the battlefield) is unaffected — no cross-clause bleed.
    lf_ramp (2026-07-13): the Redhorn Pass branch is a pure land-fetch-to-
    battlefield, so it now fires ``ramp`` instead of ``tutor``
    (``tree_synthesis._arm_land_fetch_ramp`` on the vote body's text)."""
    idents = _idents("Travel Through Caradhras")
    assert ("graveyard_makers", "you", "") in idents
    assert ("ramp", "you", "") in idents
    assert ("tutor", "you", "") not in idents


@pytest.mark.parametrize(
    "name",
    [
        "Thought Erasure",  # Surveil 1 in a spell's chain
        "Tocasia, Dig Site Mentor",  # a granted "{T}: Surveil 1."
        "Millikin",  # "{T}, Mill a card: Add {C}."
        "Sinister Concoction",  # mill a card inside a composite cost
        "Manifest Dread",  # the card not manifested goes to your graveyard
    ],
)
def test_graveyard_makers_surveil_and_self_mill_cost(name):
    """Surveil puts any number of the looked-at cards into your graveyard
    (CR 701.25a), manifest dread puts the card it doesn't manifest there
    (CR 701.62a), and a mill puts the top of your library there (CR 701.17a;
    counting one paid as a cost is the read's own decision). None is a ``Mill``
    effect, so all come through ``self_graveyard_fills``. Surveil keeps
    ``topdeck_selection`` too."""
    assert ("graveyard_makers", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        "Deep Spawn",  # "sacrifice Deep Spawn unless you mill two cards"
        "Masticore",  # "sacrifice this creature unless you discard a card"
    ],
)
def test_graveyard_makers_skips_a_tax(name):
    """A payment the card imposes to keep itself is a tax, not a graveyard
    engine a deck builds on (Dan's upkeep-payment verdict), though the milled
    or discarded card does land in your graveyard (CR 701.17a, 701.9a)."""
    assert ("graveyard_makers", "you", "") not in _idents(name)


@pytest.mark.parametrize("name", ["Unending Whisper", "Electro's Bolt"])
def test_graveyard_makers_harmonize_and_mayhem(name):
    """Harmonize (CR 702.180a) and mayhem (CR 702.187b) cast the card from your
    graveyard, like flashback: the cast-from-graveyard keyword family."""
    assert ("graveyard_makers", "you", "") in _idents(name)


def test_graveyard_makers_not_scry_or_opponent_mill():
    """A scry keeps every card in the library (CR 701.22a): Preordain is top-deck
    selection only. "Each opponent mills eight cards" (Maddening Cacophony) fills
    their graveyards: phase targets the mill at ``Controller`` under an
    ``Opponent`` wrapper, and the wrapper actor decides whose library it is."""
    assert "graveyard_makers" not in _keys("Preordain")
    assert "topdeck_selection" in _keys("Preordain")
    assert "topdeck_selection" in _keys("Thought Erasure")
    assert ("graveyard_makers", "you", "") not in _idents("Maddening Cacophony")


@pytest.mark.parametrize(
    "name",
    [
        "Maddening Cacophony",  # "Each opponent mills eight cards."
        "Bruvac the Grandiloquent",  # "If an opponent would mill …" replacement
        "Fraying Sanity",  # a Curse: "enchanted player mills X cards"
        "Curse of the Bloody Tome",  # "enchanted player's upkeep, that player mills"
    ],
)
def test_mill_of_another_players_library_is_no_self_fill(name):
    """phase writes each of these mills Controller-relative; ``effect_actor_scope``
    reads the real actor (the owning wrapper's opponent ``player_scope``, the
    replacement's ``valid_player``, an Aura's enchanted player — CR 303.4: an Aura
    can enchant any player). The player who mills fills their own graveyard
    (CR 701.17a), so neither the lane nor the self-mill preset reads it as yours."""
    assert ("graveyard_makers", "you", "") not in _idents(name)
    assert not self_mill_fill(_tree(name))


@pytest.mark.parametrize(
    "name",
    [
        "Fauna Shaman",  # "{G}, {T}, Discard a creature card: Search …"
        "Lion's Eye Diamond",  # "Discard your hand, Sacrifice ~: …"
        "Zombie Infestation",  # "Discard two cards: Create a 2/2 … Zombie"
    ],
)
def test_graveyard_makers_discard_cost(name):
    """A discard you pay as a cost moves the card from your hand to your
    graveyard (CR 701.9a), read structurally off the cost leaf."""
    assert ("graveyard_makers", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        "Mind Rot",  # an opponent discards (an effect, their graveyard)
        "Krosan Tusker",  # cycling: "Discard this card" fodder
        "Amok",  # "Discard a card at random" (CR 701.9b)
    ],
)
def test_graveyard_makers_not_other_discards(name):
    assert ("graveyard_makers", "you", "") not in _idents(name)


def test_self_mill_fill_keeps_self_and_target_player_mill():
    assert self_mill_fill(_tree("Stitcher's Supplier"))  # "mill three cards"
    assert self_mill_fill(_tree("Hedron Crab"))  # "target player mills"


def test_a_countered_spell_tucked_is_no_removal():
    """Hinder's "put that card on your choice of the top or bottom of its
    owner's library instead of into that player's graveyard" moves a spell, no
    permanent (CR 701.6a: countering a spell removes it from the stack), so it
    is no ``removal``: the key is a view over the leave links
    (ADR-0070, "the removal lanes become labels, part three"), which read no
    countered spell. Counterspell and the fixed-position counters (Memory
    Lapse, Spell Crumple) are none either; all keep ``counter_control``."""
    assert "removal" not in _keys("Hinder")
    assert "counter_control" in _keys("Hinder")
    assert "removal" not in _keys("Counterspell")
    assert "removal" not in _keys("Memory Lapse")
    assert "removal" not in _keys("Spell Crumple")


# ── Batch 5: the named-mechanic long tail (ADR-0035 Stage 2) ──────────────────


def test_monarch_makers_and_matters_split():
    """A ``BecomeMonarch`` doer (Azure Fleet Admiral) fires makers; an ``IsMonarch``
    payoff condition (Throne Warden) fires matters ONLY — the maker/payoff split
    (CR 726)."""
    assert ("monarch_makers", "you", "") in _idents("Azure Fleet Admiral")
    assert "monarch_matters" not in _keys("Azure Fleet Admiral")
    assert ("monarch_matters", "you", "") in _idents("Throne Warden")
    assert "monarch_makers" not in _keys("Throne Warden")


def test_monarch_makers_phase_drops_opponent_direction():
    """phase carries a BARE ``BecomeMonarch`` for "target opponent becomes the
    monarch" (Jared Carthalion) — it drops the give-away direction, so the lane
    fires you, MATCHING the live ``monarch`` doer's identical limitation (a shared
    phase gap, documented, not a crosswalk over-fire)."""
    assert ("monarch_makers", "you", "") in _idents("Jared Carthalion, True Heir")


def test_discover_makers_structural():
    """A ``Discover`` effect (Geological Appraiser) fires structurally (CR 701.57)."""
    assert ("discover_makers", "you", "") in _idents("Geological Appraiser")


@pytest.mark.parametrize("name", ["Bar the Gate", "Avenging Hunter"])
def test_venture_makers_fires(name):
    """A ``VentureIntoDungeon`` (Bar the Gate) / ``TakeTheInitiative`` (Avenging
    Hunter) doer fires venture_makers (CR 701.49 / the Initiative)."""
    assert ("venture_makers", "you", "") in _idents(name)


@pytest.mark.parametrize("name", ["Gloom Stalker", "Imoen, Mystic Trickster"])
def test_venture_matters_is_condition_only(name):
    """A ``CompletedADungeon`` (Gloom Stalker) / ``IsInitiative`` (Imoen) payoff
    condition fires venture_matters — and NOT makers (no venture effect)."""
    assert ("venture_matters", "you", "") in _idents(name)
    assert "venture_makers" not in _keys(name)


def test_daynight_makers_vs_matters_keyword():
    """A ``SetDayNight`` doer (Brimstone Vandal) fires makers (CR 732); a daybound
    werewolf (Reckless Stormseeker — the keyword PAYOFF) fires matters via the
    keyword field-lookup and NOT makers (no SetDayNight effect)."""
    assert ("daynight_makers", "you", "") in _idents("Brimstone Vandal")
    assert "daynight_matters" not in _keys("Brimstone Vandal")
    assert ("daynight_matters", "you", "") in _idents("Reckless Stormseeker")
    assert "daynight_makers" not in _keys("Reckless Stormseeker")


@pytest.mark.parametrize("name", ["Blink Dog", "Divine Smite"])
def test_phasing_makers_blanket_both_directions(name):
    """phasing_makers is a BLANKET maker (matching the live undirected doer): a self
    phase-out (Blink Dog — protection) and an opponent-directed phase-out (Divine
    Smite — denial) both fire you (CR 702.26)."""
    assert ("phasing_makers", "you", "") in _idents(name)


def test_phasing_makers_keyword_field_lookup():
    """ADR-0037/0038 W3: the printed Phasing KEYWORD (CR 702.26a) carries NO
    effect node at all — Breezekeeper is keywords=["Flying", "Phasing"] with
    zero abilities/triggers/statics, so the structural ``PhaseOut``/
    ``PhaseIn`` effect-node read never reaches it; a keyword-field lookup
    does."""
    assert ("phasing_makers", "you", "") in _idents("Breezekeeper")


def test_phasing_makers_grammar_recovery_and_trigger_mode_payoff():
    """ADR-0037/0038 W3: Dream Fighter's "~ and that creature phase out" is a
    genuine Unimplemented residue the shared clause grammar's "phase(s)
    in/out" verb idiom recovers to the native ``phasing`` concept (CR
    702.26a). The War Doctor's "Whenever one or more other permanents phase
    out, put a time counter on ~" is a WATCHER, not a doer — legacy's OWN
    project.py deliberately treats this as phasing_makers too (a "phasing
    payoff marker"), reproduced via phase's native ``PhaseOut`` TRIGGER
    MODE (normalizes trigger_event to "phaseout")."""
    assert ("phasing_makers", "you", "") in _idents("Dream Fighter")
    assert ("phasing_makers", "you", "") in _idents("The War Doctor")


def test_phasing_makers_combat_phase_noun_no_fire():
    """ADR-0037/0038 W3: "attacks during its controller's next combat PHASE"
    (Trench Behemoth) is a phase-of-the-TURN noun, never the CR 702.26a
    "phase(s) in/out" verb idiom — the grammar's phasing token requires the
    immediate next word be "in"/"out" precisely to keep this OFF (a
    corpus-verified over-fire class a bare "phase" keyword match once
    caught)."""
    assert "phasing_makers" not in _keys("Trench Behemoth")


@pytest.mark.parametrize("name", ["Equipoise", "Spectral Adversary"])
def test_phasing_makers_then_compound_clause_grammar_recovery(name):
    """ADR-0038 deferral sweep: a COMPOUND "..., then ... phase(s) out"
    clause anchors ``parse_clause`` on its leading verb (Equipoise —
    choose; Spectral Adversary — put counters), a real match that would
    short-circuit dispatch before the phasing idiom is ever seen; the
    ``_THEN_PHASING`` grammar arm (tried first) recognizes the CR 702.26a
    idiom in the literal-"then" continuation instead."""
    assert ("phasing_makers", "you", "") in _idents(name)


def test_phasing_makers_flip_coin_branch_descent():
    """ADR-0038 deferral sweep: Frenetic Efreet's ``PhaseOut`` lives NESTED
    inside the ``FlipCoin`` node's ``win_effect`` branch — never a
    top-level unit effect, so the per-unit ``effect_concepts`` walk misses
    it; :func:`iter_typed_nodes`'s generic deep walk reaches it (CR
    702.26, the Dementia Sliver grant-descent precedent)."""
    assert ("phasing_makers", "you", "") in _idents("Frenetic Efreet")


def test_phasing_makers_no_residue_text_fallback():
    """ADR-0038 deferral sweep: phase drops Perch Protection's WHOLE "if
    the gift was promised, all permanents you control phase out" segment —
    no ``PhaseOut`` node, no Unimplemented raw anywhere in the tree — so
    the last-resort CR 702.26a idiom match over the reminder-stripped
    oracle (:func:`_kept`) is the only read that can reach it. The
    reminder strip is load-bearing: a card that merely GRANTS the Phasing
    keyword carries the identical "phases in or out" idiom in its CR
    702.26a REMINDER text (Cloak of Invisibility), and legacy never fires
    granters."""
    assert ("phasing_makers", "you", "") in _idents("Perch Protection")
    assert "phasing_makers" not in _keys("Cloak of Invisibility")


def test_voting_makers_allplayers_gate_excludes_friend_or_foe():
    """A council/dilemma vote (Coercive Portal — ``voter_scope: AllPlayers``) fires
    voting_makers /each (CR 701.38); phase OVER-TAGS Battlebond "choose friend or
    foe" (Khorvath's Fury — ``voter_scope: ControllerLabels``) as ``Vote`` too, and
    the AllPlayers gate excludes it STRUCTURALLY (a clean improvement over the live
    raw-idiom guard)."""
    assert ("voting_makers", "each", "") in _idents("Coercive Portal")
    assert "voting_makers" not in _keys("Khorvath's Fury")


def test_ring_tempters_and_matters_split():
    """A ``RingTemptsYou`` doer (Boromir) fires ring_tempters; a buried
    ``IsRingBearer`` payoff condition with NO tempt trigger (Sauron, the Necromancer)
    fires ring_matters structurally — neither leaks into the other (CR 701.54)."""
    assert ("ring_tempters", "you", "") in _idents("Boromir, Warden of the Tower")
    assert "ring_matters" not in _keys("Boromir, Warden of the Tower")
    assert ("ring_matters", "you", "") in _idents("Sauron, the Necromancer")
    assert "ring_tempters" not in _keys("Sauron, the Necromancer")


def test_ring_matters_trigger_event_payoff():
    """ADR-0038 W1 batch-4: a top-level trigger whose event is
    ``RingTemptsYou`` (CR 701.54d "Whenever the Ring tempts you") is a
    payoff for ANY tempt, including one from a DIFFERENT card — Nazgûl
    fires BOTH ring_tempters (its own ETB tempt) AND ring_matters (its
    "Whenever the Ring tempts you, put a +1/+1 counter on each Wraith"
    payoff trigger)."""
    assert ("ring_tempters", "you", "") in _idents("Nazgûl")
    assert ("ring_matters", "you", "") in _idents("Nazgûl")


def test_ring_matters_ring_bearer_text_fallback():
    """A whole-card "Ring-bearer" reference the flat condition-tag walk
    doesn't reach — mirrors legacy's own raw-text discriminator (a
    SANCTIONED byte-identical mirror for this half): Call of the Ring's
    "whenever you choose a creature as your Ring-bearer" (no IsRingBearer
    condition node) and Dúnedain Rangers' "if you don't control a
    Ring-bearer" (a gating condition on the maker's OWN tempt trigger,
    not a separate payoff clause — still fires per legacy's own broad
    match, CR 701.54)."""
    assert ("ring_matters", "you", "") in _idents("Call of the Ring")
    assert ("ring_matters", "you", "") in _idents("Dúnedain Rangers")


def test_ring_matters_improvements_over_legacy_text_bug():
    """Two genuine crosswalk-side improvements (not shed): Ringwraiths'
    "When the Ring tempts you, return this card from your graveyard" is
    the SAME payoff shape as Nazgûl's, but legacy's own raw-text check
    requires the literal word "whenever" (it misses "When ...") — a
    legacy text-matching bug, not a deliberate doer/payoff distinction.
    One Ring to Rule Them All's Saga chapter I ("The Ring tempts you,
    then each player mills cards equal to your Ring-bearer's power")
    scales off the Ring-bearer's power — an unambiguous payoff legacy
    misses because phase splits the tempt and the mill into separate
    effect nodes, so neither one's own raw carries both "ring tempts
    you" and "ring-bearer" together; the whole-card scan reads them
    regardless of how phase split the clause."""
    assert ("ring_matters", "you", "") in _idents("Ringwraiths")
    assert ("ring_matters", "you", "") in _idents("One Ring to Rule Them All")


def test_amass_makers_new_lane():
    """An ``Amass`` effect (Aven Eternal) fires the new amass_makers lane (CR
    701.47)."""
    assert ("amass_makers", "you", "") in _idents("Aven Eternal")


def test_incubate_makers_new_lane():
    """An ``Incubate`` effect (Brimaz, Blight of Oreskos) fires the new
    incubate_makers lane (CR 701.53)."""
    assert ("incubate_makers", "you", "") in _idents("Brimaz, Blight of Oreskos")


def test_amass_incubate_keyword_fallback_np_boons():
    """np_boons task #1: a bare amass/incubate REFERENCE with no structural
    ``Amass``/``Incubate`` node (the whole clause folds into a chained
    Draw-then-X ability or a counter-spell/exile/ETB rider) still fires
    amass_makers/incubate_makers off the Scryfall keyword-array fallback
    (CR 701.47 / 701.53)."""
    assert ("amass_makers", "you", "") in _idents("Commence the Endgame")
    assert ("incubate_makers", "you", "") in _idents("Assimilate Essence")
    assert ("incubate_makers", "you", "") in _idents("Excise the Imperfect")
    assert ("incubate_makers", "you", "") in _idents("Tangled Skyline")


def test_one_time_boon_creature_cast_and_plus_one_np_boons():
    """np_boons task #2: a "one-time boon" whose quoted delayed trigger
    watches a creature-spell cast (CR 701.5a / 603.2) and grants a +1/+1
    counter (CR 122.1) fires BOTH creature_cast_trigger and plus_one_makers
    via the shared tree_synthesis idiom arms, whether phase parks the boon
    as a bare Unimplemented residue (Champions of Tyr, Tenacious Pup) or
    garbles it into a bogus PutCounter-shaped replacement node (Arcane
    Archery, March Toward Perfection)."""
    for name in (
        "Arcane Archery",
        "Champions of Tyr",
        "March Toward Perfection",
        "Tenacious Pup",
    ):
        idents = _idents(name)
        assert ("creature_cast_trigger", "any", "") in idents, name
        assert ("plus_one_makers", "you", "") in idents, name


def test_one_time_boon_noncreature_spell_excluded_np_boons():
    """np_boons task #2 negative control: a "one-time boon" watching a
    NONcreature spell cast (Valiant Batrider) never fires
    creature_cast_trigger — the word-boundary gate that keeps a bare
    "creature" substring inside "noncreature" from matching."""
    assert ("creature_cast_trigger", "any", "") not in _idents("Valiant Batrider")


def test_comet_stellar_pup_graveyard_recall_np_boons():
    """np_boons task #3: each numbered die outcome on Comet, Stellar Pup is
    its own Unimplemented ability with a full description; outcome 3's
    "return a card ... from your graveyard to your hand" recovers as the
    grammar's "bounce" token (CR 400.4/404), and graveyard_makers reads it
    via a recovered-node raw-gated arm (the raw must confirm a graveyard
    origin before a "hand" destination)."""
    assert ("graveyard_makers", "you", "") in _idents("Comet, Stellar Pup")


def test_recovered_bounce_graveyard_gate_excludes_replacement_np_boons():
    """np_boons task #3 negative control: Soulfire Grand Master's "put that
    card into your hand instead of into your graveyard as it resolves" is a
    REPLACEMENT effect (the card never touches the graveyard at all) that
    also tokenizes as "bounce" — but "graveyard" precedes "hand" nowhere in
    its raw (the destination — not origin — is what's near "graveyard"), so
    the direction gate correctly excludes it from graveyard_makers."""
    assert ("graveyard_makers", "you", "") not in _idents("Soulfire Grand Master")


def test_recovered_bounce_wants_cloning_np_boons():
    """np_boons task #3 side effect: the same "bounce" ALLOWLIST recovery
    also lets ``wants_cloning``'s self-ETB-value structural read see a
    self-ETB trigger whose effect is a genuine bounce/tuck (Quarry Colossus'
    "put target creature into its owner's library...", Psychic Pickpocket's
    connive-then-bounce) — both cmc >= 5, both real clone-worthy value."""
    assert ("wants_cloning", "you", "") in _idents("Quarry Colossus")
    assert ("wants_cloning", "you", "") in _idents("Psychic Pickpocket")


def test_rite_of_the_serpent_had_counter_condition_np_boons():
    """np_boons task #4: Rite of the Serpent's "Destroy target creature. If
    that creature had a +1/+1 counter on it, create a 1/1 green Snake
    creature token." drops the had-counter CONDITION entirely (both the
    Destroy and the Token sub_ability carry condition=None), but both
    effects are real, typed siblings in the same unit — the sibling-pairing
    + raw-text arm re-derives the missing condition and fires
    plus_one_matters (CR 122.1/603.6d), joining the Basri's Lieutenant /
    Promising Duskmage payoff class."""
    assert ("plus_one_matters", "you", "") in _idents("Rite of the Serpent")


def test_had_counter_condition_gate_excludes_unconditional_removal_np_boons():
    """np_boons task #4 negative control: a plain removal spell with no
    Token sibling at all (Terminate) never fires plus_one_matters via the
    new sibling-pairing arm."""
    assert ("plus_one_matters", "you", "") not in _idents("Terminate")


def test_adapt_matters_new_lane_np_boons():
    """np_boons task #5: Biomancer's Familiar's "{T}: The next time target
    creature adapts this turn, it adapts as though it had no +1/+1 counters
    on it." is an Adapt (CR 701.46a) re-trigger ENABLER — it never adapts
    itself, so it stays out of self_counter_grow (the doer lane) and joins
    the new, narrow adapt_matters lane instead."""
    assert ("adapt_matters", "you", "") in _idents("Biomancer's Familiar")
    assert ("self_counter_grow", "you", "") not in _idents("Biomancer's Familiar")


def test_adapt_matters_excludes_doers_np_boons():
    """np_boons task #5 negative control: a genuine Adapt DOER (Skitter Eel,
    a typed ``Adapt`` effect node) never joins adapt_matters — it stays
    self_counter_grow's population, not the enabler lane's."""
    assert ("adapt_matters", "you", "") not in _idents("Skitter Eel")
    assert ("self_counter_grow", "you", "") in _idents("Skitter Eel")


def test_had_counter_scaled_reward_np_counters():
    """np_counters item 1: the dropped "had ... +1/+1 counter(s) on it"
    look-back condition (CR 122.1 / 603.10a; Reyhan's 2020-11-10 ruling
    pins the amount to the counters the creature had) paired with a
    counter-SCALED reward fires plus_one_matters:

    * Reyhan, Last of the Abzan — a ``PutCounter`` whose count Refs
      ``EventContextAmount`` ("put that many +1/+1 counters on target
      creature"; the condition slot is empty on both her trigger units);
    * Ochre Jelly — the "had two or more" threshold form rewarding a
      ``CopyTokenOf`` ("create a token that's a copy of it ... with half
      that many +1/+1 counters"; the typed condition slot carries only the
      delayed-trigger AtNextPhase timing)."""
    assert ("plus_one_matters", "you", "") in _idents("Reyhan, Last of the Abzan")


def test_had_counter_threshold_copy_counters():
    """The same pairing on Ochre Jelly's "had two or more +1/+1 counters"
    form; phase leaves the clause unread, so this waits for our parser."""
    assert ("plus_one_matters", "you", "") in {
        (sig.key, sig.scope, sig.subject) for sig in test_signals("Ochre Jelly")
    }


def test_had_counter_scaled_reward_excludes_other_lookbacks_np_counters():
    """np_counters item 1 negative controls: the arm keys on the PAST-TENSE
    P1P1 idiom in the unit's own description, so other look-back conditions
    never fire it — Firkraag's "had to attack this combat" (an attack
    requirement, not a counter check) and Yuna, Grand Summoner's "had one
    or more counters on it" (the kind-AGNOSTIC class whose typed classmates
    — The Ozolith, Iron Apprentice — deliberately serve via counter_move /
    any_counter_makers, never a matters lane)."""
    assert ("plus_one_matters", "you", "") not in _idents(
        "Firkraag, Cunning Instigator"
    )
    assert ("plus_one_matters", "you", "") not in _idents("Yuna, Grand Summoner")


def test_fangs_of_kalonia_already_served_np_counters():
    """np_counters item 1 (Fangs of Kalonia adjudication): the "each
    creature that had a +1/+1 counter put on it this way" same-resolution
    self-reference is captured STRUCTURALLY — phase parses the doubling as
    a ``MultiplyCounter`` over ``ParentTarget`` (→ counter_doubling) and
    the placement as a ``PutCounter`` (→ plus_one_makers). Per the counter-
    doubler convention (Kalonian Hydra, Branching Evolution, Doubling
    Season: counter_doubling WITHOUT plus_one_matters), no further key is
    owed — pinned so a lane change that breaks the convention fails loud."""
    idents = _idents("Fangs of Kalonia")
    assert ("counter_doubling", "you", "") in idents
    assert ("plus_one_makers", "you", "") in idents
    assert ("plus_one_matters", "you", "") not in idents


def test_convert_adapt_self_counter_grow_np_counters():
    """np_counters item 2: Jetfire, Air Guardian's "{U}{U}{U}: Convert
    Jetfire, then adapt 3." parses as a bare ``Transform`` and the chained
    adapt (CR 701.46a — a genuine self +1/+1 grow) is dropped WHOLE (no
    node, no Unimplemented residue), so the ``convert_adapt_self_counter_
    grow`` tree_synthesis arm re-derives it via the existing
    ``synth_self_counter_grow`` marker. The test names the back face by
    its single-face name, matching phase's own card-data indexing (the
    Grizzled Angler DFC precedent). The adapt_matters lane's literal
    "adapt N" keyword-invocation veto keeps the card OUT of the enabler
    lane — it is a doer, not a cares-about."""
    idents = _idents("Jetfire, Air Guardian")
    assert ("self_counter_grow", "you", "") in idents
    assert ("adapt_matters", "you", "") not in idents


def test_dropped_counter_move_np_counters():
    """np_counters item 3: the possessed-counters relocation clause phase
    dropped WHOLE through v0.94.0 (a synthesis arm, retired at v0.104.0, which
    types it) fires counter_move + any_counter_makers — Ambitious Augmenter ("...then
    put this creature's counters on that token"; only the Token sibling
    survives) and Heroic Sacrifice (the entire delayed dies-trigger is
    gone; the card parses as only its damage-redirect replacement) join
    their 19 typed ``MoveCounters`` classmates (The Ozolith, Iron
    Apprentice, Reluctant Role Model, ...). CR 122.1."""
    for name in ("Ambitious Augmenter", "Heroic Sacrifice"):
        idents = _idents(name)
        assert ("counter_move", "you", "") in idents, name
        assert ("any_counter_makers", "you", "") in idents, name


def test_dropped_counter_move_excludes_placement_np_counters():
    """np_counters item 3 negative control: a placement of NEW counters
    ("double the number of ... counters", "put a +1/+1 counter on") never
    matches the possessive relocation idiom — Kalonian Hydra stays out of
    counter_move."""
    assert ("counter_move", "you", "") not in _idents("Kalonian Hydra")


@pytest.mark.parametrize("name", ["Cloudform", "Cryptic Coat"])
def test_facedown_makers_fires(name):
    """A ``Manifest`` (Cloudform) / ``Cloak`` (Cryptic Coat) doer fires
    facedown_makers (CR 701.40 / 701.58 / 708)."""
    assert ("facedown_makers", "you", "") in _idents(name)


def test_facedown_makers_morph_keyword():
    """A morph body (Abzan Guide) is CAST face down via the printed keyword and
    carries NO Manifest/Cloak effect — the Scryfall keyword field-lookup is the
    uniform anchor over morph/megamorph/disguise/manifest-dread (CR 708 / 702.37)."""
    assert ("facedown_makers", "you", "") in _idents("Abzan Guide")


def test_facedown_makers_excludes_facedown_predicate():
    """Dream Chisel carries a ``FaceDown`` filter PREDICATE ("face-down creature
    spells you cast cost less") but no Manifest/Cloak effect — the cares-about state
    is NOT a maker (CR 708)."""
    assert "facedown_makers" not in _keys("Dream Chisel")


def test_dice_makers_fires():
    """A ``RollDie`` effect (Adorable Kitten) fires dice_makers (CR 706)."""
    assert ("dice_makers", "you", "") in _idents("Adorable Kitten")


def test_dice_makers_recovers_spell_form_roll():
    """ADR-0038 recovery: "Roll two d6 and choose one result" lands in phase
    as an Unimplemented effect (the SPELL/COST form of a die roll, distinct
    from the native ``RollDie`` doer node); the shared grammar's "roll_die"
    token re-decorates it so dice_makers fires (CR 706)."""
    assert ("dice_makers", "you", "") in _idents("Valiant Endeavor")


def test_dice_makers_fires_roll_to_visit_attractions():
    """Command Performance's "Roll to visit your Attractions" is phase's
    ``RollToVisitAttractions`` tag — a DISTINCT node from ``RollDie`` but the
    same CR 706 die-roll action per CR 701.52a ("roll a six-sided die …");
    the concept-map maps it straight to "roll_die"."""
    assert ("dice_makers", "you", "") in _idents("Command Performance")


def test_dice_makers_nested_composite_cost():
    """Clay Golem's "{6}, Roll a d8: Monstrosity X" carries a REAL nested
    ``RollDie`` node inside its ``Composite`` cost's ``EffectCost`` — not
    surfaced as its own flat concept-node (the cost decorates as one opaque
    ``Composite`` node). ``has_structural_dice_makers``'s nested fallback
    (:func:`has_nested_roll_die`) reaches it (CR 706)."""
    assert ("dice_makers", "you", "") in _idents("Clay Golem")


def test_dice_makers_nested_granted_ability():
    """Captain Rex Nebula's "Crash Land" grant carries a REAL nested
    ``RollDie`` node inside the ``GrantAbility`` definition's chained
    ``sub_ability`` — not surfaced as its own flat concept-node (the grant
    decorates as one opaque node with no raw). The structural nested
    fallback reaches it (CR 706)."""
    assert ("dice_makers", "you", "") in _idents("Captain Rex Nebula")


def test_dice_makers_excludes_dice_reference_shape():
    """ADR-0034 shed: Pixie Guide's "Grant an Advantage — If you would roll
    one or more dice, instead roll that many dice plus one and ignore the
    lowest roll." is a REPLACEMENT modifying an EXISTING/future roll, not an
    instruction to roll (CR 706.6 / 614.1a). Through v0.66.0 it was an
    ``Unimplemented('replacement_structure')`` residue the recovery guard
    left alone; phase v0.86.0 parses it as a ``replacements[]`` entry
    (``event: RollDice``, ``die_ignore_rule: Lowest``) whose ``execute``
    carries a typed ``RollDie`` — the dice_makers gate skips a RollDie
    inside a die-roll replacement, so it stays dice_matters territory."""
    assert "dice_makers" not in _keys("Pixie Guide")


def test_dice_makers_reroll_only_synthesis():
    """Stage-A synthesis (ADR-0037/0038): Monitor Monitor's "Once each turn,
    you may pay {1} to reroll one or more dice you rolled." carries NO
    ``RollDie`` node anywhere (nested or flat) — a genuine no-residue gap.
    CR 706.8b: rerolling a stored result IS rolling that die again
    ("roll one of the kind of die noted for each of them"), so
    ``tree_synthesis._arm_dice_makers`` fills the gap from ``tree.oracle``,
    emitting the REAL "roll_die" concept."""
    assert ("dice_makers", "you", "") in _idents("Monitor Monitor")


def test_coin_flip_reads_the_flip_fixing_static():
    """Edgar, King of Figaro's "Two-Headed Coin — The first time you flip one or
    more coins each turn, those coins come up heads and you win those flips" (a
    flip whose result an effect states, CR 705.3): through v0.118.0 an
    Unimplemented residue the recovery stage's "coin_flip" token re-decorated
    (and the ``flip_result_fixer_parse_failure`` bridge gave the ``fixer``
    subject); since phase v0.131.0 a typed ``WinFirstCoinFlipSetEachTurn``
    static mode, which the coin_flip lane reads as a flip fixer."""
    idents = _idents("Edgar, King of Figaro")
    assert ("coin_flip", "you", "") in idents
    assert ("coin_flip", "you", "fixer") in idents


def test_coin_flip_recovers_modal_etb_flip():
    """ADR-0038 recovery: Molten Sentry's "As ~ enters, flip a coin. If the
    coin comes up heads, ..." lands as an Unimplemented node; the STATIC_
    TOKENS "coin_flip" row re-decorates it (CR 705.1)."""
    assert ("coin_flip", "you", "") in _idents("Molten Sentry")


def test_coin_flip_nested_granted_ability():
    """Frenetic Sliver's "All Slivers have '{0}: ... flip a coin ...'"
    carries a REAL nested ``FlipCoin`` node inside the ``GrantAbility``
    definition — not surfaced as its own flat concept-node (the grant
    decorates as one opaque node). The structural nested fallback
    (:func:`has_nested_flip_coin`) reaches it (CR 705.1)."""
    assert ("coin_flip", "you", "") in _idents("Frenetic Sliver")


def test_coin_flip_payoff_synthesis_win_loss_trigger():
    """Stage-A synthesis (ADR-0037/0038): Chance Encounter's "Whenever you
    win a coin flip, put a luck counter..." trigger CONDITION phase
    flattens to event='other', leaving no FlipCoin node at all. Legacy's
    own ``coin_flip`` category conflates doer + this payoff
    (``_sweep_detectors`` labels it "coin-flip payoffs plus flip-fixing"),
    so ``tree_synthesis._arm_coin_flip_payoff`` fills the gap from
    ``tree.oracle``, emitting the REAL "flip_coin" concept (CR 705.2)."""
    assert ("coin_flip", "you", "") in _idents("Chance Encounter")


def test_coin_flip_payoff_synthesis_win_and_lose_triggers():
    """Karplusan Minotaur's cumulative-upkeep "Flip a coin" cost payment
    leaves no residue at all, but its "Whenever you win/lose a coin flip,
    ~ deals 1 damage..." payoff triggers are caught by the SAME synthesis
    arm as Chance Encounter (CR 705.2)."""
    assert ("coin_flip", "you", "") in _idents("Karplusan Minotaur")


def test_connive_makers_nested_granted_trigger_aura():
    """Security Bypass's "Enchanted creature has 'Whenever this creature
    deals combat damage to a player, it connives.'" carries a REAL nested
    ``Connive`` node inside the static ability's ``GrantTrigger``
    modification — not surfaced as its own flat concept-node (the grant
    decorates as one opaque node). The ``iter_nested_trigger_defs`` shared
    descent (:func:`has_nested_connive`) reaches it (CR 701.50a)."""
    assert ("connive_makers", "you", "") in _idents("Security Bypass")


def test_connive_makers_nested_granted_trigger_copy_exception():
    """Copycrook's "You may have this creature enter as a copy of any
    creature ..., except it has 'Whenever this creature attacks, it
    connives.'" carries the SAME nested ``GrantTrigger``/``Connive`` shape
    as Security Bypass, but buried inside a ``BecomeCopy`` replacement's
    ``additional_modifications`` rather than a static's ``modifications``
    — the shared descent walks both (CR 701.50a)."""
    assert ("connive_makers", "you", "") in _idents("Copycrook")


def test_connive_makers_no_residue_synthesis():
    """Stage-A synthesis (ADR-0037/0038): Unstable Experiment's "Target
    player draws a card, then up to one target creature you control
    connives." — phase parses only the ``Draw`` half; the "then ... target
    creature ... connives" clause drops entirely (``sub_ability = None``,
    no node at all). ``tree_synthesis._arm_connive_makers`` fills the gap
    from ``tree.oracle``, emitting the REAL "connive" concept (CR
    701.50a)."""
    assert ("connive_makers", "you", "") in _idents("Unstable Experiment")


@pytest.mark.parametrize("name", ["Glorious Purpose", "Iron Monger, Sadistic Tycoon"])
def test_connive_makers_excludes_connive_state_payoff(name):
    """ADR-0034 shed: "Whenever a creature you control connives, ..." is a
    connive-STATE PAYOFF watching for OTHER creatures' connive action, not
    an instruction TO a permanent (CR 701.50a: "Certain spells and
    abilities instruct a permanent to connive"). Legacy's Scryfall
    ``connive`` keyword-field lookup over-fires on both cards (the keyword
    tags any card that MENTIONS the mechanic, doer or payoff alike); the
    structural read stays doer-only by construction, so connive_makers
    correctly never fires here — the payoff belongs to a separate key."""
    assert "connive_makers" not in _keys(name)


@pytest.mark.parametrize(
    "name",
    [
        "Glorious Purpose",
        "Iron Monger, Sadistic Tycoon",
        # "If a creature you control would connive, instead you draw a card,
        # then that creature connives." — a replacement of the connive event.
        "Leader, Super-Genius",
    ],
)
def test_connive_matters_reads_the_connive_payoff(name):
    """The payoff key the doer-only connive_makers leaves out: a ``Connives``
    trigger watching a creature you control, or a replacement of its connive."""
    assert ("connive_matters", "you", "") in _idents(name)


def test_connive_matters_skips_a_connive_doer():
    assert "connive_matters" not in _keys("Raffine's Informant")


@pytest.mark.parametrize("name", ["Act on Impulse", "Aloe Alchemist"])
def test_cast_from_exile_structural_permission(name):
    """A ``GrantCastingPermission`` whose permission is ``PlayFromExile`` (Act on
    Impulse — impulse exile-and-play) or ``Plotted`` (Aloe Alchemist — plot) fires
    cast_from_exile STRUCTURALLY (the batch's marquee fidelity gain over the live
    word-mirror; CR 116 / 702.170). An impulse draw off the top of your own
    library reads subject ``impulse`` (Phase B 2026-10-20: its own avenue)."""
    subject = "impulse" if name == "Act on Impulse" else ""
    assert ("cast_from_exile", "you", subject) in _idents(name)


def test_cast_from_exile_excludes_plain_exile_removal():
    """Path to Exile is an ``Exile`` REMOVAL with no play permission — not a
    cast-from-exile build-around (CR 406)."""
    assert "cast_from_exile" not in _keys("Path to Exile")


@pytest.mark.parametrize(
    "name",
    ["Gonti, Lord of Luxury", "Territorial Bruntar"],
)
def test_cast_from_exile_dig_and_reveal_until_evidence(name):
    """ADR-0038 W3 batch 5: a ``PlayFromExile`` grant reads exile-zone
    evidence from a ``Dig`` effect with ``destination == "Exile"`` (Gonti's
    "look at the top four... exile one of them face down") or an
    ``ExileFromTopUntil`` node (Territorial Bruntar's "exile cards from the
    top of your library until you exile a nonland card") preceding it in the
    SAME unit — :func:`_cast_from_exile_unit_evidence`. CR 406.1 / 601.2.
    Territorial Bruntar digs YOUR library, so it reads subject ``impulse``;
    Gonti digs an opponent's (theft) and stays bare (Phase B 2026-10-20)."""
    subject = "impulse" if name == "Territorial Bruntar" else ""
    assert ("cast_from_exile", "you", subject) in _idents(name)


def test_cast_from_exile_cost_evidence():
    """ADR-0038 W3 batch 5: Primordial Mist's activated ability pays its OWN
    exile as the COST (``EffectCost`` wrapping a ``ChangeZone{destination:
    Exile}``) — "Exile a face-down permanent you control face up: You may
    play that card this turn." Cost-role evidence counts (paid before the
    grant resolves). CR 406.1 / 601.2."""
    assert ("cast_from_exile", "you", "") in _idents("Primordial Mist")


def test_cast_from_exile_cross_unit_evidence():
    """ADR-0038 W3 batch 5: Muse Vessel splits exile-then-cast across TWO
    activated abilities — "{3}, {T}: Target player exiles a card from their
    hand." (a ``ChangeZone{Exile}`` with no grant of its own) and "{1}:
    Choose a card exiled with ~. You may play that card this turn." (the
    grant, with no local exile producer). :func:`_cast_from_exile` scans
    every unit of the FACE, not just the grant's own unit, so the artifact's
    shared exile pool still counts. CR 406.1 / 601.2."""
    assert ("cast_from_exile", "you", "") in _idents("Muse Vessel")


@pytest.mark.parametrize("name", ["Vega, the Watcher", "Misthollow Griffin"])
def test_cast_from_exile_text_idiom_fallback(name):
    """ADR-0038 W3 batch 5 — bucket-d text-idiom fallback: Vega's payoff
    Trigger carries ``spell_cast_origin: NotEquals(Hand)`` with NO exile
    zone attached structurally ("Whenever you cast a spell from anywhere
    other than your hand, draw a card."), and Misthollow Griffin's self-cast
    permission is a bare ``CastFromZone`` effect with no zone at all
    ("You may cast this card from exile."). Both are read via
    :func:`mtg_utils._card_ir.supplement._CAST_FROM_EXILE_P` against
    ``tree.oracle`` — the SAME word-grammar the OLD projection's
    ``_recover_cast_from_exile_zone`` already ran against this exact text
    (not new grammar growth). Deliberately NOT read as a bare
    ``CastFromZone``-presence structural arm: that node is reused for
    graveyard-cast grants too (Yawgmoth's Will, Snapcaster Mage) and would
    flood the lane. CR 406.1 / 601.3b."""
    assert ("cast_from_exile", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    ["Ark of Hunger", "Skyclave Shade", "Mission Briefing"],
)
def test_cast_from_exile_excludes_graveyard_sourced_grants(name):
    """ADR-0038 W3 batch 5 sheds — phase emits the SAME ``PlayFromExile``
    permission tag for a handful of cast-from-GRAVEYARD abilities that share
    the "you may cast/play it [later]" shape as a genuine exile grant, a
    real zone-fidelity gap in the substrate (not fixable from here without
    clause-grammar growth; CR 702.34 Flashback governs the graveyard zone,
    not CR 406):

    * Ark of Hunger — ``{T}: Mill a card. You may play that card this
      turn.`` (``Mill`` destination Graveyard, no exile anywhere).
    * Skyclave Shade — ``...if this card is in your graveyard and it's your
      turn, you may cast it from your graveyard this turn.`` (a dies-rider
      cast-from-graveyard permission, textually named "graveyard").
    * Mission Briefing — ``Surveil 2, then choose an instant or sorcery card
      in your graveyard. You may cast it this turn. If that spell would be
      put into your graveyard, exile it instead.`` — the ``ChangeZone{Exile}``
      sibling is a POST-cast redirect (it appears AFTER the grant in the
      unit's effect order), not the source zone; the card the grant lets you
      cast is chosen FROM the graveyard.
    """
    assert "cast_from_exile" not in _keys(name)


@pytest.mark.parametrize(
    ("name", "key"),
    [
        ("Behold the Multiverse", "foretell_makers"),
        ("Bituminous Blast", "cascade_makers"),
        ("Ancestral Vision", "suspend_makers"),
    ],
)
def test_keyword_makers_field_lookup(name, key):
    """foretell / cascade / suspend have NO typed effect tag — they ride the Scryfall
    keyword array field-lookup (CR 702.143 / 702.85 / 702.62)."""
    assert (key, "you", "") in _idents(name)


@pytest.mark.parametrize("name", ["Plague Stinger", "Bloated Contaminator"])
def test_poison_makers_keyword(name):
    """infect (Plague Stinger) / toxic (Bloated Contaminator) → poison_makers
    opponents (the poison-counter dealers, CR 702.90 / 702.164)."""
    assert ("poison_makers", "opponents", "") in _idents(name)


def test_poison_makers_excludes_corrupted_payoff():
    """Apostle of Invasion carries an ``OpponentPoisonAtLeast`` Corrupted PAYOFF
    condition but no infect/toxic/poisonous keyword — it CARES about poison, it does
    not DEAL it (CR 702.90)."""
    assert "poison_makers" not in _keys("Apostle of Invasion")


@pytest.mark.parametrize("name", ["Pit Scorpion", "Marsh Viper"])
def test_poison_makers_direct_give_player_counter(name):
    """ADR-0038 W3 batch 4: a direct ``GivePlayerCounter(poison)`` DOER with NO
    infect/toxic/poisonous keyword at all ("that player gets a poison
    counter") — the keyword-array arm can't reach it; ``_PLAYER_COUNTER_
    MAKER["poison"]`` does (CR 120.3b / 104.3d)."""
    assert ("poison_makers", "opponents", "") in _idents(name)


def test_poison_makers_word_mirror_granted_keyword():
    """Corrupted Conscience GRANTS infect to the enchanted creature ("Enchanted
    creature has infect") — a different object than the Aura's own Scryfall
    keyword array, so the keyword-bearer arm misses it; the whole-card
    ``_POISON_WORD_MIRROR`` (a SANCTIONED byte-identical mirror of legacy's own
    poison_makers word regex) recovers it (CR 702.90)."""
    assert ("poison_makers", "opponents", "") in _idents("Corrupted Conscience")


@pytest.mark.parametrize("name", ["Serpent Generator", "Ajani, Sleeper Agent"])
def test_poison_makers_nested_giver_in_created_object(name):
    """A poison ``GivePlayerCounter`` buried inside a CreateToken's own token
    definition (Serpent Generator's Snake token: "Whenever this creature
    deals damage to a player, that player gets a poison counter.") or a
    CreateEmblem's granted trigger (Ajani, Sleeper Agent's ultimate emblem:
    "target opponent gets two poison counters.") — the top-level
    ``effect_concepts`` walk only sees the CreateToken/CreateEmblem effect
    itself; :func:`iter_typed_nodes`'s deep walk reaches the nested giver
    (CR 111.7 token copiable values / CR 114.1 emblems). Ajani is an
    ADJUDICATED GAIN over legacy: the OLD lossy IR projects "You get an
    emblem with ..." as one opaque, undecomposed ``emblem``-category effect
    (verified via ``old_ir_for`` — no nested ``GivePlayerCounter`` survives),
    so legacy's poison_makers can never see into it."""
    assert ("poison_makers", "opponents", "") in _idents(name)


def test_keyword_field_lookup_immune_to_name_collision():
    """The keyword field-lookups read the STRUCTURED array — a card carrying none of
    the batch-5 keywords (Lightning Bolt) can never fire foretell/cascade/suspend/
    poison, immune to the name / ability-word collisions the deleted regex floors
    suffered (checklist #3)."""
    keys = _keys("Lightning Bolt")
    for k in ("foretell_makers", "cascade_makers", "suspend_makers", "poison_makers"):
        assert k not in keys


# ── batch 6: counter-KIND / count-operand / property cluster ─────────────────


@pytest.mark.parametrize(
    ("name", "key"),
    [
        ("Glistener Seer", "oil_counter_makers"),  # places an oil counter
        ("Petalmane Baku", "ki_counter_makers"),  # places a ki counter
        ("Boon of Safety", "shield_counter_makers"),  # places a shield counter
    ],
)
def test_off_p1p1_counter_makers(name, key):
    """A place_counter of an off-+1/+1 named kind (oil / ki / shield) fires its
    dedicated MAKER lane, scope you (CR 122.1)."""
    assert (key, "you", "") in _idents(name)


def test_counter_makers_kind_discriminates():
    """A pure +1/+1 placer (Cathars' Crusade) must NOT fire any off-+1/+1 counter
    maker — the counter_type is the whole discriminator (split-lane principle)."""
    keys = _keys("Cathars' Crusade")
    for k in ("oil_counter_makers", "ki_counter_makers", "shield_counter_makers"):
        assert k not in keys


def test_oil_counter_matters_payoff():
    """Urabrask's Anointer scales off oil counters on creatures you control — a
    Counters-OfType-oil filter predicate → oil_counter_matters (CR 122.1)."""
    assert ("oil_counter_matters", "you", "") in _idents("Urabrask's Anointer")


def test_oil_maker_is_not_an_oil_payoff():
    """A bare oil PLACER with no payoff filter (Glistener Seer) fires the maker, not
    the matters lane."""
    assert "oil_counter_matters" not in _keys("Glistener Seer")


def test_oil_counter_matters_deep_static_condition():
    """Armored Scrapgorger's / Ichor Synthesizer's "as long as it has N oil
    counters on it, it gets +X/+Y" is a self-referencing static whose
    ``HasCounters`` CONDITION lives on the containing static's OWN node —
    the concept node IS the AddPower/AddToughness modification, never its
    container, so the flat per-concept-node walk never reaches it.
    :func:`oil_counter_kind_refs`'s whole-unit deep walk does (CR 122.1)."""
    assert ("oil_counter_matters", "you", "") in _idents("Armored Scrapgorger")
    assert ("oil_counter_matters", "you", "") in _idents("Ichor Synthesizer")


def test_oil_counter_matters_deep_static_affected():
    """Ichorplate Golem's "Creatures you control with oil counters on them
    get +1/+1" carries its ``Counters`` predicate on the static's OWN
    ``affected`` field, not on the AddPower/AddToughness concept node the
    flat walk decorates (CR 122.1)."""
    assert ("oil_counter_matters", "you", "") in _idents("Ichorplate Golem")


def test_oil_counter_matters_deep_scaling_pump():
    """Kuldotha Cackler's "it gets +X/+0 ... where X is the number of
    permanents you control with oil counters on them" buries the
    Counters-OfType-oil filter inside the Pump effect's ``power`` Ref->
    ObjectCount scaling operand — a nesting depth :func:`count_operand_
    filter`'s field-name check (amount/count/value) doesn't reach (CR
    122.1)."""
    assert ("oil_counter_matters", "you", "") in _idents("Kuldotha Cackler")


def test_oil_counter_matters_deep_cost_reduction():
    """Cinderslash Ravager's "costs {1} less to cast for each permanent you
    control with oil counters on it" buries the filter inside a
    ``ModifyCost``'s ``dynamic_count`` field (CR 122.1)."""
    assert ("oil_counter_matters", "you", "") in _idents("Cinderslash Ravager")


def test_oil_counter_matters_deep_gating_subability():
    """Oil-Gorger Troll's "if you control a permanent with an oil counter
    on it, draw a card" buries the filter inside a chained sub-ability's
    ``QuantityCheck`` gating condition (CR 122.1)."""
    assert ("oil_counter_matters", "you", "") in _idents("Oil-Gorger Troll")


def test_ki_counter_matters_deep_trigger_condition():
    """ADR-0039 W8 (ki_counter_matters PROMOTED off the KEPT twelve):
    Faithful Squire's Kamigawa-flip trigger — "At the beginning of the
    end step, if there are two or more ki counters on ~, you may flip
    it" — carries its ``HasCounters`` condition on the TRIGGER's own
    ``condition`` field, one level above the flat per-concept-node walk
    (that node is the trigger's own effect,
    ``Unimplemented(name='flip')``). :func:`ki_counter_kind_refs`'s
    whole-unit deep walk (the ADR-0038 oil precedent's sibling) reaches
    it. CR 122.1."""
    assert ("ki_counter_matters", "you", "") in _idents(
        "Faithful Squire // Kaiso, Memory of Loyalty"
    )


def test_rad_counter_makers_scope_opponents():
    """A rad-counter giver (Tato Farmer) fires rad_counter_makers — fixed scope
    opponents, a mill-and-bleed kill clock (CR 729), read off GivePlayerCounter."""
    assert ("rad_counter_makers", "opponents", "") in _idents("Tato Farmer")


def test_experience_makers_scope_you():
    """An experience-counter giver (Mizzix) fires experience_makers you — a personal
    resource, the opposite direction to rad (checklist #5)."""
    assert ("experience_makers", "you", "") in _idents("Mizzix of the Izmagnus")


def test_player_counter_makers_do_not_cross():
    """The rad giver (Tato Farmer) is not an experience maker, and the experience
    giver (Mizzix) is not a rad maker — the kind routes the lane (checklist #5)."""
    assert "experience_makers" not in _keys("Tato Farmer")
    assert "rad_counter_makers" not in _keys("Mizzix of the Izmagnus")


def test_rad_counter_makers_whole_card_residue():
    """ADR-0038 W1 batch-4: most rad clauses land as an Unimplemented "get
    ... rad counters" effect the shared clause grammar's KIND-BLIND
    "get(s) ... counter(s)" token can't safely recover (it also matches
    +1/+1 / ki / oil / shield / poison / energy). Legacy's OWN detection
    is a whole-card raw-text fallback (project._RAD_REF, ANY direction,
    scope "opponents", gated to no structural rad effect) — mirrored
    byte-for-byte: Contaminated Drink's "you get half X rad counters",
    Feral Ghoul's trigger-carried "each opponent gets a number of rad
    counters", Harold and Bob, First Numens' clause buried inside a
    granted quoted ability text with NO node of any kind, and Survivor's
    Med Kit's OPPOSITE direction ("Target player loses all rad
    counters") all fire — legacy's fallback doesn't discriminate
    give vs. lose. CR 122.1i / 729."""
    for name in (
        "Contaminated Drink",
        "Feral Ghoul",
        "Harold and Bob, First Numens",
        "Survivor's Med Kit",
    ):
        assert ("rad_counter_makers", "opponents", "") in _idents(name), name


def test_experience_matters_scaler():
    """Ezuri scales a +1/+1 placement by experience counters (Ref.qty=PlayerCounter
    kind=Experience) → experience_matters you (CR 122.1)."""
    assert ("experience_matters", "you", "") in _idents("Ezuri, Claw of Progress")


def test_experience_matters_excludes_poison_player_counter():
    """A PlayerCounter scaler of a DIFFERENT kind (Mycosynth Fiend — poison) must
    NOT fire experience_matters; the kind gate is the discriminator (checklist #4)."""
    assert "experience_matters" not in _keys("Mycosynth Fiend")


def test_experience_maker_is_not_a_matters_scaler():
    """Mizzix gives experience (a maker) but carries no experience count-operand
    scaler → no experience_matters."""
    assert "experience_matters" not in _keys("Mizzix of the Izmagnus")


@pytest.mark.parametrize(
    ("name", "key"),
    [
        ("Gray Merchant of Asphodel", "devotion_matters"),  # CR 700.5
        ("Burakos, Party Leader", "party_matters"),  # CR 700.8
        ("Tribal Flames", "domain_matters"),  # CR 700.6 (BasicLandTypeCount)
    ],
)
def test_named_count_operand_payoffs(name, key):
    """A named count-operand SCALER (devotion / party / domain) fires its payoff
    lane, scope you — read off the typed Ref.qty tag."""
    assert (key, "you", "") in _idents(name)


def test_count_operand_lanes_do_not_cross():
    """The named scalers are kind-specific: a devotion scaler (Gray Merchant) is not
    party/domain, and a domain scaler (Tribal Flames) is not devotion/party."""
    gm = _keys("Gray Merchant of Asphodel")
    assert "party_matters" not in gm
    assert "domain_matters" not in gm
    tf = _keys("Tribal Flames")
    assert "devotion_matters" not in tf
    assert "party_matters" not in tf


@pytest.mark.parametrize(
    ("name", "key"),
    [
        # recall-completion b2: the DIRECT (non-Ref) named scaler — a scaler nested
        # under a wrapper the Ref-only count_operand_qty read missed.
        ("Aspect of Hydra", "devotion_matters"),  # Pump.power/toughness.value.Ref
        ("Daybreak Chimera", "devotion_matters"),  # static ModifyCost.dynamic_count
        ("Artillery Blast", "domain_matters"),  # DealDamage.amount.Offset.inner
        ("Allied Assault", "party_matters"),  # Pump.power/toughness.value.Ref
        ("Ardent Electromancer", "party_matters"),  # Mana.produced.count.Ref
    ],
)
def test_direct_named_scaler_payoffs(name, key):
    """recall-completion b2 (ADR-0034): a named count-operand scaler that is NOT a
    plain Ref on amount/count/value — nested under a Pump P/T Quantity, a DealDamage
    Offset, a Mana produced-count, or a static ModifyCost dynamic_count — fires its
    payoff lane structurally (CR 700.5 / 700.6 / 700.8)."""
    assert (key, "you", "") in _idents(name)


def test_modified_matters_payoff():
    """Chishiro places +1/+1 counters on modified creatures you control — a Modified
    filter predicate, controller you → modified_matters (CR 700.9)."""
    assert ("modified_matters", "you", "") in _idents("Chishiro, the Shattered Blade")


def test_modified_matters_trigger_subject():
    """recall-completion b2 (ADR-0034): a "whenever a MODIFIED creature you control
    attacks" trigger (Arna Kennerüd) carries the Modified predicate on the trigger
    subject (valid_card), controller you → modified_matters (CR 700.9). The
    effect/static reads never saw a trigger subject."""
    assert ("modified_matters", "you", "") in _idents("Arna Kennerüd, Skycaptain")


def test_modified_matters_excludes_plain_anthem():
    """A generic creatures-you-control anthem (Glorious Anthem) carries no Modified
    predicate → no modified_matters."""
    assert "modified_matters" not in _keys("Glorious Anthem")


def test_multicolor_matters_anthem():
    """Knight of New Alara anthems multicolored creatures you control — a ColorCount
    GE 2 predicate, controller you → multicolor_matters (CR 105.2)."""
    assert ("multicolor_matters", "you", "") in _idents("Knight of New Alara")


@pytest.mark.parametrize("name", ["Cloven Casting", "Aurora Eidolon"])
def test_multicolor_matters_trigger_subject(name):
    """recall-completion b2 (ADR-0034): a "whenever you cast a multicolored spell"
    trigger (Cloven Casting, Aurora Eidolon) carries the ColorCount GE 2 predicate on
    the trigger subject → multicolor_matters. The you-scope of an unscoped spell
    filter comes from the trigger's own scope (CR 105.2)."""
    assert ("multicolor_matters", "you", "") in _idents(name)


@pytest.mark.parametrize("name", ["Obsidian Obelisk", "Pillar of the Paruns"])
def test_multicolor_matters_mana_restriction(name):
    """A ``Mana`` effect's ``SpellType: Multicolored`` spend restriction
    ("Spend this mana only to cast a multicolored spell" — Obsidian
    Obelisk, Pillar of the Paruns) is a structural multicolor build-around
    (CR 105.2c)."""
    assert ("multicolor_matters", "you", "") in _idents(name)


def test_multicolor_matters_dropped_predicate_synthesis():
    """Stage-A synthesis (ADR-0037/0038): Fallaji Wayfarer's "Multicolored
    spells you cast have convoke." grants a keyword via a ``CastWithKeyword``
    static whose ``affected`` filter carries NO ``ColorCount`` predicate at
    all — phase drops the "multicolored" qualifier entirely, keeping it only
    in the static's description. ``tree_synthesis._arm_multicolor_matters``
    fills the gap from ``tree.oracle`` (CR 105.2)."""
    assert ("multicolor_matters", "you", "") in _idents("Fallaji Wayfarer")


@pytest.mark.parametrize("name", ["Forsaken Monument", "Conduit of Ruin"])
def test_colorless_matters(name):
    """A ColorCount EQ 0 reference (Forsaken Monument's anthem; Conduit of Ruin's
    colorless tutor, unscoped) → colorless_matters you (CR 105.2)."""
    assert ("colorless_matters", "you", "") in _idents(name)


def test_colorless_matters_trigger_subject():
    """recall-completion b2 (ADR-0034): a "whenever you cast a colorless spell"
    trigger (Kozilek's Sentinel) carries the ColorCount EQ 0 predicate on the trigger
    subject → colorless_matters (CR 105.2)."""
    assert ("colorless_matters", "you", "") in _idents("Kozilek's Sentinel")


def test_color_lanes_do_not_cross():
    """A multicolor anthem (Knight of New Alara) is not colorless, and a colorless
    anthem (Forsaken Monument) is not multicolor — the comparator/count splits."""
    assert "colorless_matters" not in _keys("Knight of New Alara")
    assert "multicolor_matters" not in _keys("Forsaken Monument")


def test_colorless_matters_cost_role_sacrifice():
    """ADR-0037/0038 W3: a COST-role colorless filter is still a genuine
    cares-about hook (Barrage Tyrant: "{2}{R}, Sacrifice another
    colorless creature: …" — a narrow colorless_matters-ONLY exception to
    the cost-role skip; the cost node itself is a ``Composite`` bundling
    Mana + Sacrifice, so :func:`iter_cost_leaves` recurses to the
    Sacrifice leaf carrying the ``ColorCount EQ 0`` target filter). CR
    105.2."""
    assert ("colorless_matters", "you", "") in _idents("Barrage Tyrant")


def test_colorless_matters_condition_site():
    """ADR-0037/0038 W3: the colorless-count CONDITION sibling of the
    existing Power-threshold condition-site read — "if you control
    another colorless creature" (Dominator Drone's ETB, filter controller
    ``ScopedPlayer`` under an ``Opponent`` player_scope wrapper) / "as
    long as you control no other colorless creatures" (Dust Stalker's
    end-step bounce, filter controller ``You``). CR 105.2 / 208.1."""
    assert ("colorless_matters", "you", "") in _idents("Dominator Drone")
    assert ("colorless_matters", "you", "") in _idents("Dust Stalker")


def test_colorless_matters_reference_idiom_synthesis():
    """ADR-0038 deferral sweep unit 6: phase drops the "colorless"
    qualifier off a cast-restriction/cost-reduction entirely (Herald of
    Kozilek: "Colorless spells you cast cost {1} less to cast" —
    ``cost_reduction`` carries no ``ColorCount`` predicate at all), the
    SAME class of gap ``_arm_multicolor_matters`` already closes for
    multicolor. ``tree_synthesis._arm_colorless_matters`` (ported
    verbatim from the OLD-IR's own
    ``supplement._recover_colorless_subject``, SIDECAR #24e) synthesizes
    the REFERENCE node from ``tree.oracle``, gated on
    ``has_structural_colorless_matters`` so a card the typed read already
    covers never doubles. Grizzled Angler // Grisly Anglerfish's front
    face ("if there is a colorless creature card in your graveyard,
    transform this creature") is the DFC case — the synthesis arm reads
    THIS face's own ``tree.oracle`` (the test names the single face,
    matching how phase's own card-data.json stores DFC faces as separate
    records). CR 105.2c."""
    assert ("colorless_matters", "you", "") in _idents("Herald of Kozilek")
    assert ("colorless_matters", "you", "") in _idents("Grizzled Angler")


def test_power_matters_high():
    """Shaman of the Great Hunt scales off creatures you control with power 4 or
    greater — a fixed PtComparison Power GE, controller you → power_matters."""
    assert ("power_matters", "you", "") in _idents("Shaman of the Great Hunt")


def test_low_power_matters():
    """Arabella scales off creatures you control with power 2 or less — a fixed
    PtComparison Power LE → low_power_matters (the go-low split, CR 208.1)."""
    assert ("low_power_matters", "you", "") in _idents("Arabella, Abandoned Doll")


def test_power_lanes_split_by_direction():
    """High-power and low-power are inherently different properties (split-lane): a
    GE payoff (Shaman) is not low_power; an LE payoff (Arabella) is not power."""
    assert "low_power_matters" not in _keys("Shaman of the Great Hunt")
    assert "power_matters" not in _keys("Arabella, Abandoned Doll")


def test_power_removal_target_not_a_build_around():
    """ "Destroy target creature with power 4 or greater" (Big Game Hunter) is a
    controller-any REMOVAL target, not a you-controlled build-around → no
    power_matters (checklist #6)."""
    assert "power_matters" not in _keys("Big Game Hunter")


# ADR-0038 W3 batch 2 unit 5 — the low_power_matters (and sibling power_
# matters/multicolor_matters/colorless_matters/vanilla_matters) shared
# _predicate_build_around widening: a trigger's OWN watched-subject filter
# ("whenever a creature you control with power N or less enters/attacks" —
# Ezuri, Claw of Progress, Cavalcade of Calamity) was never read at all
# (iter_concepts only surfaces role=effect/cost/static concepts, never a
# trigger's bare valid_card). CR 208.1 / 207.2c.
@pytest.mark.parametrize(
    "name",
    [
        "Cavalcade of Calamity",
        "Ezuri, Claw of Progress",
        "Irreverent Gremlin",
        "MacCready, Lamplight Mayor",
        "Marketwatch Phantom",
        "Mentor of the Meek",
        "Neighborhood Guardian",
        "Overseer of Vault 76",
        "Raid Bombardment",
        "Saradoc, Master of Buckland",
        "Serra Redeemer",
        "Shirei, Shizo's Caretaker",
        "Snarling Gorehound",
        "Vicious Clown",
        "Welcoming Vampire",
        "Wispdrinker Vampire",
    ],
)
def test_low_power_matters_trigger_subject_arm(name):
    assert ("low_power_matters", "you", "") in _idents(name)


def test_low_power_matters_unconditional_static_arm():
    """Delney, Streetwise Lookout's CantBeBlockedBy/DoubleTriggers modes
    carry no ``modifications`` list — their OWN static concept-decoration
    is empty (the previous ``if unit.statics`` gate skipped them) — but
    ``.affected`` still gates a real power-N build-around. CR 208.1."""
    assert ("low_power_matters", "you", "") in _idents("Delney, Streetwise Lookout")


def test_low_power_matters_nested_generic_effect_static_arm():
    """Merry-Go-Round's Attraction Visit ("Creatures you control with power
    2 or less gain horsemanship until end of turn") nests its static
    INSIDE the trigger's one-shot ``GenericEffect.static_abilities`` —
    :func:`iter_static_defs`'s def-level walk (the :func:`iter_mod_sites`
    sibling) reaches it regardless of unit origin. CR 208.1."""
    assert ("low_power_matters", "you", "") in _idents("Merry-Go-Round")


def test_low_power_matters_ability_target_and_delayed_trigger_arm():
    """Subira, Tulzidi Caravanner's first ability carries the PtComparison
    on the ACTIVATED ABILITY's own ``target`` field (not the nested
    CantBeBlocked static's bare ``ParentTarget`` affected); the second
    ability's delayed trigger carries it on
    ``CreateDelayedTrigger.condition.trigger.valid_source`` — the Boros
    Reckoner/damage-reflect nesting precedent
    (:func:`iter_delayed_trigger_condition_defs`). CR 208.1."""
    assert ("low_power_matters", "you", "") in _idents("Subira, Tulzidi Caravanner")


def test_predicate_build_around_sibling_lane_bonus_gains():
    """The SAME shared widening also closes gaps in the already-promoted
    sibling lanes (unaffected by residual status, proven correct by this
    batch): Threefold Signal's "Each spell you cast that's exactly three
    colors has replicate" (a mode-only CastWithKeyword static, no
    modifications list) -> multicolor_matters; Mycoid Shepherd / Challenger
    Troll's trigger/static power-4+-or-greater watchers -> power_matters.
    Zero regression verified: colorless_matters and vanilla_matters stay
    byte-identical to the pre-widening corpus census."""
    assert ("multicolor_matters", "you", "") in _idents("Threefold Signal")
    assert ("power_matters", "you", "") in _idents("Mycoid Shepherd")
    assert ("power_matters", "you", "") in _idents("Challenger Troll")


@pytest.mark.parametrize("name", ["Muraganda Petroglyphs", "Ruxa, Patient Professor"])
def test_vanilla_matters(name):
    """A HasNoAbilities payoff (Muraganda's symmetric anthem; Ruxa's you-controlled
    vanilla care) → vanilla_matters you (CR 113.3)."""
    assert ("vanilla_matters", "you", "") in _idents(name)


def test_coin_flip_doer():
    """Krark instructs a coin flip — a FlipCoin effect → coin_flip you (CR 705.1)."""
    assert ("coin_flip", "you", "") in _idents("Krark, the Thumbless")


def test_coin_flip_excludes_die_roll():
    """A die-roller (Adorable Kitten — RollDie → dice_makers, CR 706) carries no
    FlipCoin effect; coin and dice stay split."""
    assert "coin_flip" not in _keys("Adorable Kitten")


def test_opponent_discard_hand_attack():
    """Mind Rot forces a targeted player to discard — a Discard effect whose
    recipient is a targeted player → opponent_discard opponents (CR 701.9)."""
    assert ("opponent_discard", "opponents", "") in _idents("Mind Rot")


def test_opponent_discard_excludes_self_loot():
    """A self-loot (Faithless Looting — "draw two, then discard two", a you-scoped
    discard) is the ported discard_makers lane, NOT opponent_discard (checklist #5)."""
    assert "opponent_discard" not in _keys("Faithless Looting")


def test_opponent_discard_excludes_target_player_loot():
    """ "Target player draws a card, then discards a card" (Cephalid Looter) tags the
    discard recipient ``ParentTarget`` — but a SIBLING draw names the same single
    targeted player, so the controller self-targets to filter cards, not a hand
    attack (checklist #4 — loot role, not opponent_discard)."""
    assert "opponent_discard" not in _keys("Cephalid Looter")


# ── ADR-0038 W4 giants: opponent_discard wheel-wrapper + reveal-choose arms ──


def test_opponent_discard_wheel_wrapper_is_each():
    """Wheel of Fortune's own discard node ("Each player discards their
    hand, then draws seven cards.") tags its recipient plain ``Controller``
    — the per-iteration actor of the ability-level ``player_scope: All``
    loop, not a real self-target. :func:`discard_recipient_scope` alone
    reads that as "you" and skips it; the wrapper-actor fallback
    (:func:`effect_owner_player_scope` == "All") resolves it to the
    symmetric ``each`` (CR 701.9 — the wheel hits every player, including
    opponents). The extra "opponents"-scope duplicate the LEGACY kept-word
    mirror emits for this same wheel effect is a mirror over-fire, not a
    second genuine signal — it stays absent."""
    idents = _idents("Wheel of Fortune")
    assert ("opponent_discard", "each", "") in idents
    assert ("opponent_discard", "opponents", "") not in idents


def test_opponent_discard_wheel_wrapper_per_opponent_edict():
    """Burglar Rat's "each opponent discards a card" ETB carries the SAME
    plain-``Controller`` recipient shape as the symmetric wheel, but its
    wrapper actor is ``Opponent`` (:data:`_OPP_DISCARD_ACTORS`), not
    ``All`` — the per-opponent edict resolves to ``opponents``, disjoint
    from the symmetric-wheel ``each`` arm above. CR 701.9 / 102.2."""
    assert ("opponent_discard", "opponents", "") in _idents("Burglar Rat")


def test_opponent_discard_reveal_choose_discard_that_card():
    """Thoughtseize's "reveal hand, choose a card, THAT player discards
    THAT card" resolves through phase's ``DiscardCard`` tag (count=1,
    target=ParentTarget — the just-identified player from the sibling
    ``RevealHand``), distinct from a self-count ``Discard`` ("discards N
    cards"). Folding ``DiscardCard`` into the same "discard" concept
    (crosswalk.py ``EFFECT_CONCEPTS``) surfaces the entire reveal-and-
    choose hand-attack family (Duress, Inquisition of Kozilek, Coercion)
    through the existing recipient-scope read. CR 701.9 / 701.9a."""
    assert ("opponent_discard", "opponents", "") in _idents("Thoughtseize")


def test_opponent_discard_discardcard_excludes_card_reference():
    """Sindbad's "draw a card and reveal it. If it isn't a land card,
    discard it" ALSO carries a ``DiscardCard target=ParentTarget`` node —
    but here ``ParentTarget`` back-references the just-REVEALED CARD (a
    ``RevealTop`` producer, landmine #7i: phase back-reference tags are
    POSITION-relative), never a player. The sibling-``reveal_hand`` gate
    (only a player-facing ``RevealHand`` legitimizes a DiscardCard's
    ParentTarget as a player) keeps this self card-filter OUT — it is
    NOT a hand attack."""
    assert "opponent_discard" not in _keys("Sindbad")


def test_opponent_discard_symmetric_watcher():
    """Spirit Cairn's "whenever A PLAYER discards a card, you may pay {W}…"
    watches EITHER player (phase leaves both ``valid_card.controller`` and
    ``valid_target`` unset — the identical shape a genuinely self-only
    watcher like Archfiend of Ifnir's cycling trigger also carries, so no
    typed field distinguishes them). The per-unit reminder-stripped
    ``description`` text check (:data:`_SYMMETRIC_DISCARD_WATCH_RX`) is
    the sole discriminator; it fires opponent_discard ALONGSIDE
    discard_matters (a symmetric watcher pays off both self- and
    opponent-discards — CR 701.9 / 102.2), matching the design precedent
    already set for this card in the retained kept-word mirror's tail."""
    idents = _idents("Spirit Cairn")
    assert ("opponent_discard", "opponents", "") in idents
    assert ("discard_matters", "you", "") in idents


def test_opponent_discard_excludes_self_only_watcher():
    """Archfiend of Ifnir's "whenever you cycle or discard a card" is
    SELF-only (CR 702.29a) — the identical unscoped typed shape Spirit
    Cairn's symmetric watcher carries, but its description text never
    matches ``\\ba player discards\\b``, so the text-mirror fallback
    correctly leaves it out of opponent_discard (discard_matters only)."""
    idents = _idents("Archfiend of Ifnir")
    assert "opponent_discard" not in {k for k, _s, _su in idents}
    assert ("discard_matters", "you", "") in idents


def test_opponent_discard_excludes_same_target_draw_then_discard():
    """Compulsive Research's "target player draws three cards. Then that
    player discards two cards unless they discard a land card" tags its
    discard recipient ``ParentTarget`` with a sibling draw naming the SAME
    targeted ``Player`` — the identical Cephalid-Looter loot shape
    (:func:`_is_target_player_loot`): the controller can point this at
    themselves to filter cards, so it is not treated as a forced
    opponent-only hand attack, matching Cephalid Looter's precedent."""
    assert "opponent_discard" not in _keys("Compulsive Research")


def test_opponent_discard_excludes_laquatus_creativity():
    """ADR-0038 W5 tails: Laquatus's Creativity's "target player draws
    cards equal to the number of cards in their hand, then discards that
    many cards" is the SAME Cephalid-Looter loot shape as Compulsive
    Research — the discard's ``ParentTarget`` recipient and the sibling
    draw's ``Player`` recipient name the SAME single targeted player, so
    :func:`_is_target_player_loot` excludes it too (CR 701.9 / 701.8a).
    Legacy's inclusion of this card (but not Cephalid Looter, whose
    near-identical "target player draws a card, then discards a card"
    phrasing is structurally the same shape) is driven by the deleted
    kept-word mirror's incidental phrase adjacency, not a principled
    distinction — Laquatus's own text has no "that player discards"
    substring for the mirror to match on either, so this is purely a
    same-shape structural exclusion, no text quirk in play."""
    assert "opponent_discard" not in _keys("Laquatus's Creativity")


def test_opponent_discard_vote_per_choice_effect_opponent():
    """ADR-0038 W5 tails: Capital Punishment's "Each opponent ...
    discards a card for each taxes vote" lives under a ``Vote``
    ``per_choice_effect`` branch, not the unit's own direct effect chain
    — :func:`iter_typed_nodes`'s deep walk finds the buried ``Discard``
    node, and the branch's OWN ``player_scope: Opponent`` (found by the
    lane-local :func:`_nested_owner_player_scope`, since neither
    ``per_choice_effect`` nor a Vote branch's own wrapper is on the
    shared :func:`effect_owner_player_scope`'s fixed effect/sub_ability/
    execute/mode_abilities chain) resolves the per-opponent edict
    scope. CR 701.9 / 701.38 (Vote)."""
    assert ("opponent_discard", "opponents", "") in _idents("Capital Punishment")


def test_opponent_discard_vote_per_choice_effect_each():
    """ADR-0038 W5 tails: Sail into the West's "each player may discard
    their hand and draw seven cards" Vote branch carries ``player_scope:
    All`` on its OWN ``per_choice_effect`` wrapper — the SAME
    :func:`_nested_owner_player_scope` descent resolves the symmetric
    wheel scope ``each``, matching the Wheel-of-Fortune wrapper-fallback
    precedent one level deeper (behind a Vote, not a bare ability). CR
    701.9 / 701.38."""
    assert ("opponent_discard", "each", "") in _idents("Sail into the West")


def test_opponent_discard_grant_ability_definition_wheel():
    """ADR-0038 W5 tails: Mindlash Sliver's granted "{1}, Sacrifice ~:
    Each player discards a card." lives under a static's ``GrantAbility.
    definition`` — a field :func:`effect_owner_player_scope`'s fixed
    chain never reaches either (the same gap Capital Punishment's Vote
    branch hits). :func:`_nested_owner_player_scope` resolves the
    granted ability's OWN ``player_scope: All`` to the symmetric ``each``
    wheel scope. CR 701.9 / 613.1f (Layer 6 ability-granting continuous
    effect)."""
    assert ("opponent_discard", "each", "") in _idents("Mindlash Sliver")


def test_opponent_discard_team_scoped_grant_stays_each_no_opponents():
    """ADR-0038 W5 tails: Azra Bladeseeker's clause-grammar-recovered
    "each player on your TEAM may discard a card" (phase drops the whole
    clause to an ``Unimplemented`` residue re-decorated via the
    ``discard`` ALLOWLIST row) carries no typed player field of its own
    — the owner fallback reads the ability's ``player_scope: All`` and
    resolves ``each``, matching legacy's own recovered-node read. A
    "your team" restriction is 2HG-scoped and never reaches a true
    opponent (CR 102.2 defines "opponent" against every OTHER player),
    so this stays the SAME single ``each`` identity a genuine
    "each player" wheel gets — no separate "opponents" identity is
    manufactured for it."""
    idents = _idents("Azra Bladeseeker")
    assert ("opponent_discard", "each", "") in idents
    assert ("opponent_discard", "opponents", "") not in idents


# ── ADR-0038 W6 endgame: opponent_discard structural closers ────────────────


@pytest.mark.parametrize("name", ["Memory Jar", "Magus of the Jar"])
def test_opponent_discard_delayed_trigger_inherited_scope(name):
    """:func:`_nested_owner_player_scope` (ADR-0038 W6 endgame) is now an
    ANCESTOR-INHERITED read, not merely the immediate parent's own field.
    Memory Jar / Magus of the Jar's OWN discard ("At the beginning of the
    next end step, each player discards their hand and returns...") sits
    inside a ``CreateDelayedTrigger`` (CR 603.7)'s ``.effect`` — an
    ``S_effect`` wrapper with NO ``player_scope`` field of its own at all —
    several ``SequentialSibling`` hops below the ROOT ability's
    ``player_scope: All``. The delayed trigger's discard now inherits the
    ability-wide "each" scope, joining the SAME wheel-mirror-duplicate shed
    class ``test_opponent_discard_wheel_wrapper_is_each`` already pins (the
    legacy byte-mirror's redundant "opponents" tag for this same
    each-scoped discard is not a second genuine signal)."""
    idents = _idents(name)
    assert ("opponent_discard", "each", "") in idents
    assert ("opponent_discard", "opponents", "") not in idents


def test_opponent_discard_replacement_valid_player_breathstealers_crypt():
    """Breathstealer's Crypt: "If a player would draw a card, instead they
    draw a card and reveal it. If it's a creature card, that player
    discards it unless they pay 3 life." parses to a REPLACEMENT unit
    (CR 614.1/614.6) whose ``DiscardCard{target: ParentTarget}`` chains
    back through a ``RevealTop`` (no player field of its own, only
    ``.player``) — the SAME position-relative shape Sindbad's self card-
    filter has, so the reveal-sibling veto alone can't tell them apart.
    The replacement's OWN ``valid_player: AnyPlayer`` field is the
    authoritative direction instead (:data:`_REPLACEMENT_VALID_PLAYER_
    SCOPE`): it replaces ANY player's draw, including yours — the SAME
    "a wheel hits you too" convention this lane already applies to
    ``All``-scoped wrappers, so scope is the symmetric ``each``, not a
    one-sided ``opponents``. The Cephalid-Looter loot veto does NOT apply
    here even though the replaced ``Draw`` shares the identical
    ``ParentTarget`` position tag — both share it only because they chain
    off the same replaced event, not because a controller aimed a loot at
    one player."""
    idents = _idents("Breathstealer's Crypt")
    assert ("opponent_discard", "each", "") in idents


def test_opponent_discard_choose_opponent_bound_fervent_mastery():
    """Fervent Mastery: "If the {2}{R}{R} cost was paid, an opponent
    discards any number of cards, then draws that many cards." parses to
    a root ``Choose{choice_type: Opponent}`` (CR 601.2c) immediately
    followed by a ``Discard{target: Controller}`` — the chosen opponent
    has no typed carrier of its own, so :func:`_choose_opponent_bound_
    discard`'s immediate-successor POSITION read supplies the direction.
    The card's OWN second, unrelated "discard three cards at random"
    self-cost deep in the same chain (post-tutor, a genuine ``Controller``
    target) stays excluded — it is not the Choose's immediate successor."""
    assert ("opponent_discard", "opponents", "") in _idents("Fervent Mastery")


@pytest.mark.parametrize("name", ["Nebuchadnezzar", "Hint of Insanity"])
def test_opponent_discard_sibling_reveal_backref(name):
    """A recovered ``discard`` residue (the post-giants ALLOWLIST row)
    carries NO typed recipient of its own — its whole clause is an
    ``Unimplemented`` token: Nebuchadnezzar's "Then that player discards
    all cards with that name revealed this way", Hint of Insanity's "That
    player discards all nonland cards with the same name as another card
    in their hand." :func:`_sibling_reveal_direction` reads the direction
    off the SAME unit's ``RevealHand`` sibling instead (its ``target``
    field uses the identical ``_SCOPE_FIELDS`` shape a discard's own
    recipient does) — both cards' reveal names an ``Opponent``/``Player``,
    establishing the "that player" back-reference the prose defers to.
    CR 701.9 / 701.20 (Reveal)."""
    assert ("opponent_discard", "opponents", "") in _idents(name)


def test_opponent_discard_sibling_reveal_backref_rise_fall():
    """Rise // Fall's "Fall" half ("Target player reveals two cards at
    random from their hand, then discards each nonland card revealed
    this way.") is the SAME recovered-discard-with-sibling-reveal shape
    as Nebuchadnezzar/Hint of Insanity, on a genuinely SEPARATE per-face
    phase record (the test names the "Fall" face, not the whole card) — a
    beyond-legacy recall gain (the split-card legacy IR doesn't reach
    this face at all), adjudicated genuine per the ADR-0038 recall-
    completion note (role-aware: a real payoff arm, not a conflation)."""
    assert ("opponent_discard", "opponents", "") in _idents("Fall")


def test_opponent_discard_buried_grant_ability_reveal_dementia_sliver():
    """Dementia Sliver's granted "{T}: Choose a card name. Target opponent
    reveals a card at random from their hand. If that card has the chosen
    name, that player discards it." buries BOTH the ``RevealHand`` and the
    ``DiscardCard{target: ParentTarget}`` inside the SAME tribal static's
    ``GrantAbility.definition`` chain — invisible to :meth:`AbilityUnit.
    has_effect`'s fixed-chain read. :func:`_unit_has_nested_reveal_hand`'s
    full :func:`iter_typed_nodes` deep scan (ADR-0038 W6 endgame) finds
    the buried sibling reveal, admitting the ``DiscardCard`` arm past the
    reveal-sibling veto; ``ParentTarget`` then resolves ``opponents``
    directly (CR 613.1f)."""
    assert ("opponent_discard", "opponents", "") in _idents("Dementia Sliver")


def test_opponent_discard_text_only_face_tree_oblivion():
    """Consign // Oblivion's "Oblivion" half ("Target opponent discards
    two cards.") has NO phase record at all (phase never emits Aftermath
    second halves), so production coverage is the W2c text-only face tree
    (``tree.units == ()``) ``trees_for`` synthesizes off the bulk face
    (task #76) — this function's ENTIRE units-scoped structural walk is a
    no-op for it, so the ADR-0038 W6 endgame last-resort raw sweep
    (:data:`_TEXT_ONLY_OPP_DISCARD_RX`) is the only possible read. Driven
    // Despair's "Despair" half ("that player discards a card", a back-
    reference into a GRANTED trigger's quoted text with no "opponent"/
    "target player"/"each player" anchor at all) is correctly NOT
    matched — a genuinely un-closed gap, not force-fit this session."""
    tree = _text_only_face_tree("Consign // Oblivion", "Oblivion")
    assert tree is not None
    assert tree.units == ()  # zero typed substrate — text idioms only
    idents = {
        (s.key, s.scope, s.subject)
        for s in extract_crosswalk_signals(as_signal_tree(tree), keywords=frozenset())
    }
    assert ("opponent_discard", "opponents", "") in idents


def test_opponent_discard_excludes_past_tense_watcher_condition():
    """Tinybones, Trinket Thief's "At the beginning of each end step, if
    an opponent discarded a card this turn, you draw a card and you lose
    1 life." has NO discard EFFECT node anywhere in its tree — only a
    ``Draw``/``LoseLife`` reward gated by a ``QuantityComparison``
    CONDITION reading ``CardsDiscardedThisTurn{player: Opponent}``.
    A condition doesn't itself cause a discard (CR 608.2b: a spell or
    ability performs the actions in its effect, not its conditions) — this
    is structurally the SAME "cares about a past discard" shape the
    disjoint ``discard_matters`` lane already covers, never a genuine
    opponent_discard member. The legacy byte-mirror's "an opponent
    discarded" text match is a mass-shed OVER-FIRE, adjudicated and
    negative-pinned this session. Its activation ("Each opponent with no
    cards in hand loses 10 life") is the empty-hand payoff, the only
    opponent_discard ident it carries."""
    assert {
        i for i in _idents("Tinybones, Trinket Thief") if i[0] == "opponent_discard"
    } == {("opponent_discard", "opponents", "empty_hand")}


def test_opponent_discard_excludes_self_discard_then_unrelated_count():
    """Azula, Ruthless Firebender's "Whenever Azula attacks, you may
    discard a card. Then you get an experience counter for each player
    who discarded a card this turn." has a genuine ``Discard{target:
    Controller}`` node — but it is YOUR OWN optional self-discard (the
    ``discard_outlet`` lane's territory), not opponent-directed; the
    trailing "for each player who discarded a card this turn" is an
    UNRELATED dropped-clause experience-counter TALLY, never a second
    discard effect. Legacy's "player... discarded a card" text match
    fires on the tally clause's own wording, an OVER-FIRE — adjudicated
    and negative-pinned this session (CR 608.2b)."""
    assert "opponent_discard" not in _keys("Azula, Ruthless Firebender")


# ── ADR-0039 W7 BRIDGES wave: opponent_discard residual closers ─────────────


def test_opponent_discard_unless_clause_recovered():
    """A discard-payoff "unless" clause phase's parser fails wholesale —
    Tainted Specter's "Target player discards a card unless they put a card
    ... on top of their library". GRADUATED off the ``opp_discard_unless_clause``
    bridge at the v0.118.0 bump: the recovered discard's ``OTHER_PLAYER`` mark
    reads the direction (``_opponent_discard``). CR 118.12a / 701.9a."""
    assert ("opponent_discard", "opponents", "") in _idents("Tainted Specter")


# ── phase v0.66.0 pin bump adjudications (corpus signal diff, 2026-08-29) ────


def test_v066_donate_superlative_player_bridge():
    """BRIDGE ``donate_superlative_player_unbound_subject``: "the player who
    controls the most Wizards gains control of ~" (Thoughtbound Primoc) —
    phase v0.46.0's fail-closed subject binder parks the give-away as an
    ``unbound_subject`` residue (a typed ``GiveControl`` through v0.45.0).
    CR 110.2 — the card hands itself to whichever player wins the
    comparison, the same give-away direction the typed read serves."""
    assert ("donate_makers", "you", "") in _idents("Thoughtbound Primoc")


def test_v086_emblem_self_reference_damage_is_structural():
    """Chandra, Spark Hunter's ultimate emblem "this emblem deals 3 damage to any
    target" (CR 114.1): an ``unbound_subject`` residue at v0.66.0 (bridged as
    ``emblem_self_reference_damage_unbound_subject``), a typed nested
    ``DealDamage{target: Any}`` again at v0.86.0 (phase-rs/phase#8169) — the
    direct_damage lane serves it with no bridge; "any target" reaches a player by
    rule (CR 115.4)."""
    assert ("direct_damage", "you", "") in _idents("Chandra, Spark Hunter")


def test_v066_each_source_power_rider_recovered():
    """Master of the Wild Hunt's
    "Each Wolf tapped this way deals damage equal to its power to target
    creature" — phase v0.53.0 (#7322) fails the per-source rider CLOSED as
    ``each_source_unrepresentable_rider`` (a typed DealDamage at v0.45.0); two
    ledger bridges served it until phase v0.104.0, when the ``damage`` recovery
    arms (removal, creature_ping) began reading the parked clause.
    CR 120.3 — a creature source dealing power-scaled damage to a creature
    (the creature_ping doer) that removes it (CR 701.8a territory)."""
    keys = _keys("Master of the Wild Hunt")
    assert "removal" in keys
    assert "creature_ping" in keys


def test_v066_cheat_into_play_conditional_kept_destination():
    """Part in Friendship's "If its mana value is less than or equal to the
    number of lands you control, put it onto the battlefield. Otherwise
    put it into your hand." — phase v0.66.0 models the conditional branch
    as ``RevealUntil.kept_destination_if = [<cmc filter>, "Battlefield"]``
    beside ``kept_destination: Hand`` (the Otherwise branch); the lane reads
    the Battlefield branch as the same put (CR 608.2c)."""
    assert _cheat_subjects_of("Part in Friendship") == {"Creature"}


def test_v066_opponent_discard_you_and_each_residue():
    """Eumidian Wastewaker's "you and defending player each discard a card
    or sacrifice a permanent" — an ``unbound_subject`` residue at v0.66.0
    recovered by the "discard" token with no recipient; the residue's own
    "you and defending player … each discard" clause carries the direction
    (CR 506.2 — the defending player is the attacker's opponent; CR
    701.9a)."""
    assert ("opponent_discard", "opponents", "") in _idents("Eumidian Wastewaker")


def test_v066_each_source_deals_damage_batch_shape():
    """phase v0.66.0's ``EachSourceDealsDamage{sources, amount: Ref(Power,
    BatchSource), recipient: Shared{data}}`` batch node (v0.53.0 #7322) —
    "each creature you control that's a Wolf or a Werewolf deals damage
    equal to its power to that creature" (Moonlight Hunt: creature_ping +
    removal, CR 120.3 / 701.8a) and Sarkhan the Mad's -X "each Dragon you
    control deals damage equal to its power to target player"
    (direct_damage + damage_equal_power, CR 120.1). A ``DealDamage{amount:
    Ref(Power, Anaphoric)}`` through v0.45.0; the lanes read the shared
    recipient through ``damage_recipient``."""
    # Moonlight Hunt's shared recipient is a ``TriggeringSource`` back-
    # reference to its "Choose target creature you don't control" sibling
    # (no type words of its own — never a ``removal`` member); Sarkhan's
    # -X targets "target player or planeswalker" (an ``Or``), so his batch
    # is ALSO planeswalker removal.
    assert "creature_ping" in _keys("Moonlight Hunt")
    sarkhan = _keys("Sarkhan the Mad")
    assert {"direct_damage", "damage_equal_power", "removal"} <= sarkhan


def test_v066_tapper_engine_sheds_self_tap_cost():
    """Myr Battlesphere's "you may tap X untapped Myr you control" is a
    COST paid to power its own pump/damage (CR 118.1 — an action necessary
    to take another action), which phase v0.66.0 types as
    ``PayCost{cost: TapCreatures}`` instead of a ``SetTapState`` effect.
    ``tapper_engine`` ("repeatable tappers to neutralize threats") never
    described tapping your own team as a cost — the v0.45.0 membership was
    a false positive the typed cost removes; the card's real payoffs
    stay."""
    keys = _keys("Myr Battlesphere")
    assert "tapper_engine" not in keys
    assert {"direct_damage", "combat_trigger_boost", "token_maker"} <= keys


@pytest.mark.parametrize("name", ["Myr Battlesphere", "Hellrider"])
def test_damage_to_the_attacked_defender_is_not_removal(name):
    """ "The player or planeswalker it's attacking" (phase v0.118.0's
    ``AttackedPlayerOrPlaneswalker``) is what the creature attacks (CR 508.1b):
    the card picks no permanent, so it is direct damage, never removal."""
    keys = _keys(name)
    assert "direct_damage" in keys
    assert "removal" not in keys


def test_v066_damage_prevention_sheds_redirection():
    """Carom's "The next 1 damage that would be dealt to target creature
    this turn is dealt to another target creature instead." is a
    REDIRECTION replacement effect (CR 614.1), not a prevention effect
    (CR 615.1) — phase v0.66.0 types it as ``CreateDamageReplacement``
    (dropped entirely through v0.45.0, when the kept text mirror
    over-served it as ``damage_prevention``). It stays a ``damage_redirect``
    member."""
    keys = _keys("Carom")
    assert "damage_prevention" not in keys
    assert "damage_redirect" in keys


def test_v066_ability_word_is_not_a_keyword():
    """Shadow of the Goblin's "Undying Vengeance" is an ABILITY WORD (its
    ability is a spellcast damage trigger), which phase mis-read as the
    Undying KEYWORD through v0.45.0 — synthesizing a dies-return trigger
    with a +1/+1 counter the card never has. v0.66.0 drops the phantom:
    no ``dies_recursion`` / ``plus_one_matters`` / ``graveyard_makers``,
    while the real spellcast payoff stays."""
    keys = _keys("Shadow of the Goblin")
    assert not {"dies_recursion", "plus_one_matters", "graveyard_makers"} & keys
    assert {"direct_damage", "spellcast_matters"} <= keys


def test_opponent_discard_unless_pay_graduated_structural():
    """Remorseless Punishment GRADUATED off the ``opp_discard_unless_clause``
    bridge at the v0.66.0 pin bump (phase v0.65.0 #7830): "Target opponent
    loses 5 life unless that player discards two cards or sacrifices ..."
    now parses as the unit's own ``LoseLife{target: Opponent}`` payoff with
    the discard as a ``Discard`` leaf of the unit's ``unless_pay.cost``
    ``OneOf`` (payer: the targeted ``Player``) —
    ``keyword_mechanics._unless_pay_opponent_discard`` reads it
    structurally. Membership preserved, mechanism graduated. CR 608.2c /
    701.9a (the targeted opponent's own hand-to-graveyard discard)."""
    from mtg_utils._card_ir.crosswalk import iter_cost_leaves, tag_of

    tree = _tree("Remorseless Punishment")
    leaves = [
        tag_of(leaf)
        for u in tree.units
        for leaf in iter_cost_leaves(
            getattr(getattr(u.node, "unless_pay", None), "cost", None)
        )
    ]
    assert "Discard" in leaves
    assert ("opponent_discard", "opponents", "") in _idents("Remorseless Punishment")


def test_opponent_discard_unless_clause_wand_of_ith_served_independently():
    """Wand of Ith carries the SAME "Unsupported unless clause" residue
    class as Tainted Specter/Remorseless Punishment (its second branch),
    but resolves independently via a genuine typed
    ``DiscardCard{target: ParentTarget}`` node on its FIRST branch — never
    reaches the bridge's gap at all."""
    assert ("opponent_discard", "opponents", "") in _idents("Wand of Ith")


def test_opponent_discard_for_scaling_promoted_structural():
    """PROMOTED off the ``opp_discard_for_scaling_dominant_token`` ledgered
    bridge (ADR-0039 grammar sprint, task #82): Bladecoil Serpent's "When
    ~ enters, for each {B}{B} spent to cast it, each opponent discards a
    card." — a mana-spent scaling prefix (CR 601.2f) is phase's own
    DOMINANT recovered token ("for"), never the wrapped clause's own verb
    ("discard"). The clause still recovers a concept="discard" node via
    the ADR-0038 ALLOWLIST token, but with no recipient field of its own
    — ``_opponent_discard``'s ``fire()`` now resolves the direction
    in-line off the residue's own preserved text
    (``_OPP_DISCARD_SCALING_PREFIX_RX``), scope "opponents" (CR 701.9)."""
    assert ("opponent_discard", "opponents", "") in _idents("Bladecoil Serpent")


def test_opponent_discard_tk_sticker_recovered():
    """Yawgmoth Merfolk Soul's Unfinity Stickers "{TK}{TK} — When ~ leaves
    the battlefield, target player discards a card." parks WHOLESALE as an
    ``Unimplemented('unknown')`` residue. GRADUATED off the
    ``opp_discard_tk_sticker_parse_failure`` bridge at the v0.118.0 bump: the
    recovered discard's ``OTHER_PLAYER`` mark reads the direction. CR 123.1 /
    603.6c."""
    assert ("opponent_discard", "opponents", "") in _idents("Yawgmoth Merfolk Soul")


def test_opponent_discard_words_of_waste_replacement_effect():
    """Words of Waste's "{1}: The next time you would draw a card this turn,
    each opponent discards a card instead." (CR 614.1a): a
    ``CreateDrawReplacement`` whose ``replacement_effect`` is a ``Discard``
    under an ``Opponent`` ``player_scope`` — one of the ability's effects, the
    opponents', never your own discard outlet (CR 701.9)."""
    assert "discard_outlet" not in _keys("Words of Waste")
    assert ("opponent_discard", "opponents", "") in _idents("Words of Waste")


def test_opponent_discard_fungal_shambler_dropped_conjunct_bridge():
    """The ``opp_discard_fungal_shambler_dropped_conjunct`` ledgered
    bridge: Fungal Shambler's "Whenever ~ deals damage to an opponent,
    you draw a card and that opponent discards a card." — phase
    structures the first conjunct (a typed ``Draw{recipient: Controller}``)
    but the second conjunct drops WHOLESALE, zero residue anywhere in the
    tree. CR 701.9."""
    assert ("opponent_discard", "opponents", "") in _idents("Fungal Shambler")


def test_opponent_discard_mindculling_second_conjunct():
    """Mindculling's "You draw two cards and target opponent discards two
    cards." (CR 701.9): phase v0.118.0 types the second conjunct's Discard,
    which it dropped through v0.104.0 (the retired
    ``opp_discard_mindculling_dropped_conjunct`` ledger bridge)."""
    assert ("opponent_discard", "opponents", "") in _idents("Mindculling")


def test_opponent_discard_driven_despair_missing_face_bridge():
    """The ``opp_discard_driven_despair_missing_face`` ledgered bridge:
    Driven // Despair's "Despair" half has NO phase record at all (the
    SAME Aftermath-back-half gap ``opponent_discard``'s own W2c text-only
    tree arm closes for Consign // Oblivion), but its granted-ability
    quoted text ("that player discards a card") is a back-reference with
    no "target opponent"/"target player"/"each player" anchor the
    pre-existing text-only sweep requires — served by this bridge
    instead. Built via the W2c text-only path directly (not ``_idents``'s
    phase-record lookup) mirroring
    :func:`test_opponent_discard_text_only_face_tree_oblivion` — this
    face has no phase record to look up at all."""
    tree = _text_only_face_tree("Driven // Despair", "Despair")
    assert tree is not None
    idents = {
        (s.key, s.scope, s.subject)
        for s in extract_crosswalk_signals(as_signal_tree(tree), keywords=frozenset())
    }
    assert ("opponent_discard", "opponents", "") in idents


def test_opponent_discard_jagged_poppet_promoted_structural():
    """PROMOTED off the ``opp_discard_jagged_poppet_combat_scaling``
    ledgered bridge (ADR-0039 grammar sprint, task #82): Jagged Poppet's
    "Hellbent — Whenever ~ deals combat damage to a player, if you have
    no cards in hand, that player discards cards equal to the damage." —
    the "discard cards equal to the damage" clause recovers via the
    "discard" ALLOWLIST token, but the trigger's own bare ``Player``
    valid_target (not an explicit Opponent-shaped actor) carries no
    typed recipient of its own. ``_opponent_discard``'s ``fire()`` now
    resolves it lane-locally: a combat-damage-to-a-player trigger's
    recipient can only be a DEFENDING (non-active) player (CR 506.2 /
    510.1b) — never the attacker themselves — so this exact idiom
    directionally resolves to "opponents"."""
    assert ("opponent_discard", "opponents", "") in _idents("Jagged Poppet")


# ── batch 7: phase / control / terminal-effect cluster + keyword survivors ────


@pytest.mark.parametrize(
    "name",
    ["Aurelia, the Warleader", "Moraug, Fury of Akoum", "Combat Celebrant"],
)
def test_extra_combats_additional_combat_phase(name):
    """An AdditionalPhase effect whose phase is a combat phase → extra_combats you
    (CR 505 / 506)."""
    assert ("extra_combats", "you", "") in _idents(name)


def test_extra_combats_excludes_extra_turn():
    """An extra TURN (Time Warp — ExtraTurn → extra_turns) is a different effect tag,
    never extra_combats."""
    assert "extra_combats" not in _keys("Time Warp")


def test_extra_combats_excludes_vanilla():
    """A vanilla creature carries no AdditionalPhase → no extra_combats."""
    assert "extra_combats" not in _keys("Grizzly Bears")


@pytest.mark.parametrize(
    "name", ["Goblin Electromancer", "Helm of Awakening", "Ruby Medallion"]
)
def test_cost_reduction_static_reduce(name):
    """A static ModifyCost of direction Reduce over a class of spells → cost_reduction
    you (CR 601.2f). Helm of Awakening (all spells, controller null) fires alongside
    the you-cast reducers — the controller is NOT gated, only direction."""
    assert ("cost_reduction", "you", "") in _idents(name)


def test_cost_reduction_excludes_tax():
    """Thalia's "noncreature spells cost {1} more" is a ModifyCost of direction Raise
    → excluded by the direction gate (the live _COST_INCREASE screen)."""
    assert "cost_reduction" not in _keys("Thalia, Guardian of Thraben")


@pytest.mark.parametrize("name", ["Discontinuity", "Hierophant Bio-Titan"])
def test_cost_reduction_excludes_residual_self_discount(name):
    """Phase marks 220/226 "this spell costs" self-discounts affected=SelfRef
    (the existing gate), but 6 residual cards parse as Typed[Card] +
    spell_filter=null — the SAME shape as Helm of Awakening's symmetric
    reducer, distinguishable only by the static's own description
    (phase_parse_errors [P8], refined 2026-07-02). The node-local
    "this spell costs" screen (mirror of the live _COST_SELF_DISCOUNT)
    keeps them out; Helm-class symmetric reducers still fire (pinned by
    test_cost_reduction_static_reduce)."""
    assert "cost_reduction" not in _keys(name)


def test_cost_reduction_excludes_ramp_rock():
    """A flat ramp rock (Sol Ring) carries no ModifyCost static → no cost_reduction."""
    assert "cost_reduction" not in _keys("Sol Ring")


@pytest.mark.parametrize("name", ["Training Grounds", "Fervent Champion"])
def test_cost_reduction_reduce_ability_cost(name):
    """ADR-0038 W3 batch 4: a ``ReduceAbilityCost{Reduce}`` static (a
    v0.20.0 typed mode DISTINCT from ``ModifyCost`` — CR 601.2f/118.7 covers
    activated-ability costs too) → cost_reduction you. Training Grounds
    (generic creatures-you-control team reducer, ``affected=Typed``) and
    Fervent Champion (a keyword-scoped "Equip abilities that target ~"
    reducer, ``affected=None`` — the reduction rides ``keyword``+``activator``
    fields, not a filter)."""
    assert ("cost_reduction", "you", "") in _idents(name)


def test_cost_reduction_any_node_description_residue():
    """Ghostfire Blade's "~'s equip ability costs {2} less to activate if it
    targets a colorless creature" fails phase's static parser entirely
    (an ``Unimplemented`` node, "Static pattern matched but line failed
    static parser") — read off that node's OWN description via the SAME
    three textual gates (genuine reducer, not a self-discount, not an
    increase) the deleted ``_COST_REDUCER_MIRROR`` applied, node-scoped
    (ADR-0038 W3 batch 4). CR 601.2f/118.7."""
    assert ("cost_reduction", "you", "") in _idents("Ghostfire Blade")


def test_cost_reduction_whole_tree_kept_mirror_fallback():
    """Henzie "Toolbox" Torre's second sentence ("Blitz costs you pay cost
    {1} less for each time you've cast your commander from the command zone
    this game") has NO node at all anywhere in phase's record — not even an
    Unimplemented placeholder. The final kept-mirror text fallback (the SAME
    three gates, scanned per-clause over the reminder-stripped face oracle)
    is the only path to it (ADR-0038 W3 batch 4). CR 601.2f/118.7."""
    assert ("cost_reduction", "you", "") in _idents('Henzie "Toolbox" Torre')


def test_cost_reduction_excludes_multi_sentence_self_discount():
    """Geistlight Snare: "This spell costs {1} less to cast if you control a
    Spirit. It also costs {1} less to cast if you control an enchantment."
    — the self-discount tell only names "this spell costs" in the FIRST
    sentence; the "It also costs ... less" continuation is the SAME rider,
    not an unrelated clause, so the kept-mirror fallback's self-discount
    veto is CARD-LEVEL (searches the whole reminder-stripped oracle), not
    per-clause — otherwise the second sentence would slip through and
    false-fire (ADR-0038 W3 batch 4; the structural arm ALSO independently
    excludes it via ``affected=SelfRef``)."""
    assert "cost_reduction" not in _keys("Geistlight Snare")


@pytest.mark.retirement_canary
def test_self_discount_continuation_parked_canary():
    """Retirement canary for the recovery seam's ``self_discount`` token (the
    clause grammar's "It also costs … less" row): phase parks Geistlight Snare's
    second self-discount sentence, "It also costs {1} less to cast", as a residue
    of its own (``unbound_subject``) that names no "this spell"."""
    import json

    from mtg_utils.testkit import test_phase_records

    raw = json.dumps(test_phase_records("Geistlight Snare"))
    assert '"description": "It also costs {1} less to cast"' in raw, (
        "recovery self_discount: RETIRE-READY — phase no longer parks Geistlight "
        "Snare's second self-discount sentence as a residue. Drop the grammar "
        "row, the ALLOWLIST token, the cost_reduction skip and this canary."
    )


def test_cost_reduction_named_keyword_cost_beyond_legacy_gain():
    """ADR-0038 W3 batch 4 adjudicated GAIN (beyond legacy's narrow 6-keyword
    closed list — blitz/cycling/kicker/flashback/escape/ninjutsu): Warbringer's
    "Dash costs you pay cost {2} less" is a genuine CR 601.2f/118.7 alternative-
    cost reducer (Dash IS an alternative cost, CR 702.109) even though legacy's
    OLD arm never recognized it. Pinned as an intentional beyond-legacy
    precision widening, not a shed."""
    assert ("cost_reduction", "you", "") in _idents("Warbringer")


@pytest.mark.parametrize("name", ["Donate", "Bazaar Trader", "Harmless Offering"])
def test_donate_makers_give_away(name):
    """A GiveControl whose recipient is a non-you player (a targeted player or an
    explicit opponent) → donate_makers you (CR 110.2, checklist #2)."""
    assert ("donate_makers", "you", "") in _idents(name)


def test_donate_makers_excludes_theft():
    """Control Magic STEALS (GainControl → gain_control), the opposite direction —
    never donate_makers."""
    assert "donate_makers" not in _keys("Control Magic")


def test_donate_makers_excludes_control_reset():
    """Brooding Saurian's "each player gains control of permanents they own" is a
    GainControlAll control-RESET, not a give-away → no donate_makers."""
    assert "donate_makers" not in _keys("Brooding Saurian")


@pytest.mark.parametrize(
    "name",
    [
        "Alexios, Deimos of Kosmos",  # ScopedPlayer: "each player's upkeep, that
        # player gains control of Alexios"
        "Risky Move",  # ScopedPlayer: "each player's upkeep, that player gains
        # control of this enchantment"
        "Blim, Comedic Genius",  # TriggeringPlayer: combat damage → "that player
        # gains control of target permanent you control"
        "Kain, Traitorous Dragoon",  # TriggeringPlayer: combat damage → "that
        # player gains control of Kain"
        "Drooling Ogre",  # TriggeringPlayer: "whenever a player casts an
        # artifact spell, that player gains control of this creature"
        "Discerning Financier",  # ParentTargetController: "Choose another
        # player. That player gains control of target Treasure you control"
        "Goblin Festival",  # ParentTargetController: "choose one of your
        # opponents. That player gains control of this enchantment"
    ],
)
def test_donate_makers_dynamic_recipient_recovers(name):
    """ADR-0038 recovery: phase's ``ScopedPlayer`` / ``TriggeringPlayer`` /
    ``ParentTargetController`` recipient tags are all "that player" back-
    references :func:`_scope_from_player_node` doesn't resolve --
    :func:`control_recipient_scope`'s local ``_DONATE_RECIPIENT_SCOPES``
    mapping closes the gap (CR 110.2)."""
    assert ("donate_makers", "you", "") in _idents(name)


def test_donate_makers_mass_self_give_away_via_theft_tag():
    """Sky Swallower's "target opponent gains control of all other
    permanents you control" is phase's ``GainControlAll`` THEFT tag, but
    the beneficiary is a non-you player and the target is YOUR OWN board
    (controller='You') — the SAME give-away direction as a native
    GiveControl, mirroring the first ``_gives_control_to_other`` branch
    (CR 110.2)."""
    assert ("donate_makers", "you", "") in _idents("Sky Swallower")


def test_donate_makers_excludes_owned_control_reset_via_theft_tag():
    """Herald of Leshrac's "each player gains control of each land they own
    that you control" carries an ``Owned`` target predicate — a
    control-RESET to the original OWNER (CR 110.2a), not a give-away, even
    though it's shaped like Sky Swallower's mass GainControlAll."""
    assert "donate_makers" not in _keys("Herald of Leshrac")


@pytest.mark.parametrize(
    "name",
    [
        "Crag Saurian",  # "that source's controller gains control"
        "Contested War Zone",  # "that creature's controller gains control"
        "Starke of Rath",  # "That permanent's controller gains control"
        "Fractured Loyalty",  # "that spell or ability's controller gains control"
        "Act of Authority",  # "its controller gains control"
    ],
)
def test_donate_makers_excludes_revenge_idiom(name):
    """ADR-0034 shed: the "'s controller gains/gain control" idiom hands
    control to whoever's SOURCE damaged/destroyed/targeted the permanent —
    a consequence of an OPPONENT's own action, never a deliberate gift.
    Live's own ``_DONATE_RAW`` deliberately excludes this phrasing (it
    lives only in the SEPARATE gain_control theft-exclusion regex,
    ``_GIVE_CONTROL_AWAY``); recovering it wholesale via
    ``_gives_control_to_other`` pulled these 5 cards in as false positives
    (corpus-measured, not assumed) — :data:`_CONTROL_REVENGE_RE` excludes
    them, matching legacy's narrower scope."""
    assert "donate_makers" not in _keys(name)


def test_donate_makers_excludes_ambiguous_clash_control_flip():
    """ADR-0034 shed: Captivating Glance's clash-based control swap targets
    "enchanted creature" — an unrestricted Aura target, not guaranteed to
    be something YOU control. The winning/losing branches are symmetric
    (either player could gain it), so this is not a clean "you give away
    YOUR OWN permanent" doer."""
    assert "donate_makers" not in _keys("Captivating Glance")


def test_donate_makers_excludes_granted_revenge_tax():
    """ADR-0034 shed: Custody Battle's granted "at the beginning of YOUR
    upkeep, target opponent gains control of this creature unless YOU
    sacrifice a land" is scoped relative to the ENCHANTED creature's OWN
    controller (whoever that is), not necessarily the Aura's caster —
    mechanically a tax-or-lose-it THREAT typically cast on an opponent's
    creature, not a self-donate."""
    assert "donate_makers" not in _keys("Custody Battle")


def test_donate_makers_recovers_regex_gap_intervening_clause():
    """Coveted Jewel's "that player draws three cards and gains control of
    this artifact" is a genuine donate (CR 110.2), but legacy's own
    ``_DONATE_RAW`` regex requires "that player" IMMEDIATELY followed by
    "gains control of" — the intervening "draws three cards and" clause
    defeats the literal match. The structural read has no such adjacency
    requirement, closing a genuine legacy RECALL gap (not an over-fire)."""
    assert ("donate_makers", "you", "") in _idents("Coveted Jewel")


def test_donate_makers_recovers_subjunctive_gain_form():
    """Assault Suit's "you may have that player gain control of equipped
    creature" uses the subjunctive "gain" (no trailing "s") after "may
    have" — legacy's ``_DONATE_RAW`` regex requires the indicative "gains
    control of" and misses this surface variation. The structural read
    (typed recipient + scope) is form-agnostic."""
    assert ("donate_makers", "you", "") in _idents("Assault Suit")


@pytest.mark.parametrize("name", ["Call the Crash", "Current Curriculum"])
def test_conjure_makers_structural(name):
    """A Conjure effect → conjure_makers you (DD2 / DD5)."""
    assert ("conjure_makers", "you", "") in _idents(name)


def test_conjure_makers_excludes_ability_name_false_positive():
    """Silvanus's Invoker's ability is NAMED "Conjure Elemental" but carries no
    Conjure effect node — the structural read drops the live \\bconjure\\b regex
    false-positive (fidelity gain)."""
    assert "conjure_makers" not in _keys("Silvanus's Invoker")


def test_conjure_makers_excludes_token_maker():
    """A token maker (Krenko — make_token) is a different effect tag, not Conjure."""
    assert "conjure_makers" not in _keys("Krenko, Mob Boss")


@pytest.mark.parametrize("name", ["Alley Grifters", "Aether Membrane"])
def test_blocked_matters_trigger_event(name):
    """A becomes_blocked (attacker-side) or blocks (blocker-side) trigger →
    blocked_matters you (CR 509)."""
    assert ("blocked_matters", "you", "") in _idents(name)


def test_blocked_matters_excludes_attacks_trigger():
    """An attacks-only trigger (Arabella) is attack_matters, not blocked_matters."""
    assert "blocked_matters" not in _keys("Arabella, Abandoned Doll")


def test_initiative_makers_take_the_initiative():
    """A TakeTheInitiative effect → initiative_makers you, read distinctly from the
    venture concept it folds into so venture_makers still co-fires (CR 727)."""
    ids = _idents("Caves of Chaos Adventurer")
    assert ("initiative_makers", "you", "") in ids
    assert ("venture_makers", "you", "") in ids  # the co-fire is preserved


def test_initiative_makers_excludes_pure_venture():
    """Acererak ventures into a dungeon (VentureIntoDungeon) but never takes the
    initiative → venture_makers yes, initiative_makers NO."""
    keys = _keys("Acererak the Archlich")
    assert "venture_makers" in keys
    assert "initiative_makers" not in keys


def test_initiative_matters_condition():
    """Passageway Seer's "if you have the initiative" payoff (IsInitiative condition)
    → initiative_matters you; it also takes the initiative → initiative_makers."""
    ids = _idents("Passageway Seer")
    assert ("initiative_matters", "you", "") in ids
    assert ("initiative_makers", "you", "") in ids


def test_initiative_matters_excludes_take_only():
    """A take-only initiative card (Caves of Chaos Adventurer) carries no IsInitiative
    condition → initiative_makers yes, initiative_matters NO (checklist #4)."""
    keys = _keys("Caves of Chaos Adventurer")
    assert "initiative_makers" in keys
    assert "initiative_matters" not in keys


def test_initiative_matters_excludes_monarch():
    """A monarch card (Azure Fleet Admiral — IsMonarch designation) is a different
    designation → no initiative_matters."""
    assert "initiative_matters" not in _keys("Azure Fleet Admiral")


@pytest.mark.parametrize("name", ["Time Stop", "Sundial of the Infinite"])
def test_end_the_turn_structural(name):
    """An EndTheTurn effect → end_the_turn you (CR 725)."""
    assert ("end_the_turn", "you", "") in _idents(name)


def test_end_the_turn_excludes_extra_turn():
    """Time Warp's ExtraTurn (→ extra_turns) is a different effect tag, never
    end_the_turn."""
    assert "end_the_turn" not in _keys("Time Warp")


def test_end_the_turn_recovery_promoted():
    """CR 725 — Obeka's player-scoped grant ("The player whose turn it is
    may end the turn") is an Unimplemented effect the ADR-0038 shared
    clause grammar re-decorates (a new player-subject peel + verb tag), so
    the SAME typed read Time Stop/Sundial of the Infinite use fires here
    too, no marker special-case."""
    assert ("end_the_turn", "you", "") in _idents("Obeka, Brute Chronologist")


@pytest.mark.parametrize(
    "name", ["Bojuka Bog", "Angel of Finality", "Author of Shadows"]
)
def test_opponent_exile_makers_graveyard_hate(name):
    """A ChangeZone (Graveyard → Exile) targeting a whole player's graveyard, or
    opponent-scoped, → opponent_exile_makers opponents (CR 406, graveyard hate).
    Author of Shadows ("exile all opponents' graveyards") is a crosswalk_only
    fidelity GAIN over the live word-mirror."""
    assert ("opponent_exile_makers", "opponents", "") in _idents(name)


def test_opponent_exile_makers_reads_whose_graveyard_through_the_shared_read():
    """The owner is :func:`crosswalk.graveyard_exile_kind`'s to say: a player
    the card picks is hate ("Exile X target cards from target player's
    graveyard" — Suffer the Past), and a player exiling a card of their own
    choice from their own graveyard is not ("choose a player at random. That
    player exiles an instant or sorcery card from their graveyard" — Wildfire
    Devils, which copies it: the exile's actor is the graveyard's owner)."""
    assert ("opponent_exile_makers", "opponents", "") in _idents("Suffer the Past")
    assert "opponent_exile_makers" not in _keys("Wildfire Devils")


def test_opponent_exile_makers_excludes_self_blink():
    """Cloudshift exiles and returns YOUR creature (origin not Graveyard) → no
    opponent_exile_makers."""
    assert "opponent_exile_makers" not in _keys("Cloudshift")


def test_opponent_exile_makers_reads_replacement():
    """Leyline of the Void's GY→exile is a REPLACEMENT on cards an opponent owns
    (Phase B 2026-10-20: ``graveyard_exile_replacement_side``, CR 614.1a);
    Kalitas's "would die" replacement names the controller, not the owner."""
    assert ("opponent_exile_makers", "opponents", "") in _idents("Leyline of the Void")
    assert "opponent_exile_makers" not in _keys("Kalitas, Traitor of Ghet")


def test_opponent_exile_makers_excludes_any_card_exile():
    """Scavenging Ooze exiles a single CARD from a graveyard (target a Typed card, not
    a player) — ambiguous with self-graveyard-exile-for-value, so the player-target
    gate correctly excludes it (matching the live, which also does not fire it)."""
    assert "opponent_exile_makers" not in _keys("Scavenging Ooze")


@pytest.mark.parametrize("name", ["Bitter Work", "Boom Scholar"])
def test_exhaust_makers_keyword(name):
    """The Scryfall Exhaust keyword → exhaust_makers you (CR 702.177)."""
    assert ("exhaust_makers", "you", "") in _idents(name)


def test_boast_makers_keyword_co_fires_attack_matters():
    """The Scryfall Boast keyword → boast_makers you AND attack_matters you (the live
    preset co-fire, CR 702.142)."""
    ids = _idents("Dragonkin Berserker")
    assert ("boast_makers", "you", "") in ids
    assert ("attack_matters", "you", "") in ids


def test_boast_exhaust_keyword_negative():
    """A card without the Boast / Exhaust keyword (Young Pyromancer) fires neither."""
    keys = _keys("Young Pyromancer")
    assert "boast_makers" not in keys
    assert "exhaust_makers" not in keys


@pytest.mark.parametrize("name", ["Chord of Calling", "Venerated Loxodon"])
def test_convoke_makers_keyword(name):
    """The Scryfall Convoke keyword (the BEARER) → convoke_makers you (CR 702.51)."""
    assert ("convoke_makers", "you", "") in _idents(name)


def test_convoke_makers_recovers_static_granter():
    """Corrected classification (ADR-0037/0038 W1 batch-3, replaces the old
    ``test_convoke_makers_excludes_granter``): Chief Engineer GRANTS
    convoke ("Artifact spells you cast have convoke.") via a typed
    ``CastWithKeyword`` static — a real structural read
    (:func:`cast_with_keyword_name`), not a Scryfall keyword-field lookup
    (Chief Engineer carries no ``Convoke`` keyword itself). CR 702.51: the
    grant lets YOUR creatures help pay for those spells, the same "convoke
    doer" capability the keyword-BEARER form represents — legacy's own
    corpus detection already conflates both roles under one key, so the
    old "excludes_granter" assertion was pinning a residual GAP, not an
    intended exclusion. The prior corpus-vs-legacy diff confirmed all 9
    live_only granter cards (Chief Engineer among them) are genuine
    convoke_makers members."""
    assert ("convoke_makers", "you", "") in _idents("Chief Engineer")


def test_convoke_makers_recovers_next_spell_grant():
    """Wand of the Worldsoul's "{T}: The next spell you cast this turn has
    convoke." is a ONE-SHOT ``GrantNextSpellAbility`` effect — a DIFFERENT
    typed shape than the always-on ``CastWithKeyword`` static (Chief
    Engineer) but the SAME CR 702.51 granter capability, read via
    :func:`granted_next_spell_keyword`."""
    assert ("convoke_makers", "you", "") in _idents("Wand of the Worldsoul")


def test_convoke_makers_recovers_dfc_face_granter():
    """Eirdu, Carrier of Dawn // Isilu, Carrier of Twilight's front face
    ("Creature spells you cast have convoke.") carries the SAME
    ``CastWithKeyword`` static shape as Chief Engineer — the DFC/split
    granter tail (Dazzling Theater, Caetus, Sea Tyrant of Segovia) that
    production's front-face-selection happens to resolve to the
    convoke-bearing half in every corpus case."""
    assert ("convoke_makers", "you", "") in _idents("Eirdu, Carrier of Dawn")


@pytest.mark.parametrize("name", ["Storm-Kiln Artist", "Archmage Emeritus"])
def test_magecraft_matters_keyword(name):
    """The Scryfall Magecraft keyword (the only reachable anchor — the trigger lives
    in stripped reminder text) → magecraft_matters you (CR 207.2c)."""
    assert ("magecraft_matters", "you", "") in _idents(name)


def test_magecraft_matters_excludes_plain_spellcast():
    """Young Pyromancer's "whenever you cast an instant or sorcery" carries no
    Magecraft keyword (no "or copy" clause) → spellcast_matters, not magecraft."""
    assert "magecraft_matters" not in _keys("Young Pyromancer")


# ── batch 8: mana / card-flow / removal / pump / library-top cluster ─────────


@pytest.mark.parametrize(
    "name",
    [
        "Mana Reflection",  # ProduceMana replacement, Multiply x2
        "Virtue of Strength",  # Multiply x3 (basic lands)
        "Crypt Ghast",  # TapsForMana trigger, produced.contribution Additional
    ],
)
def test_mana_amplifier_structural(name):
    """A mana doubler fires mana_amplifier (CR 106.4 / 605.1 / 614.1): the
    ProduceMana Multiply replacement (Mana Reflection) and the tap-for-mana
    additional-contribution trigger (Crypt Ghast — a structural read of the
    live raw tail)."""
    assert ("mana_amplifier", "you", "") in _idents(name)


def test_mana_amplifier_excludes_plain_ramp():
    """A plain producer (Sol Ring — a ramp effect, no replacement/Additional)
    is acceleration, never a doubler."""
    assert "mana_amplifier" not in _keys("Sol Ring")


def test_mana_amplifier_excludes_single_land_ramp_aura():
    """Wild Growth's "enchanted land … adds an additional {G}" watches ONE
    attached land (valid_card ``AttachedTo``) — a ramp Aura, not a class-wide
    doubling engine; the Typed-class gate excludes it."""
    assert "mana_amplifier" not in _keys("Wild Growth")


# ADR-0038 W3 batch 2 unit 1 — the ``TriggerEventManaType`` produced-tag arm
# ("add one mana of any type that [land/permanent] produced" — CR 106.4 /
# 605): a DISTINCT typed shape from the ``Additional``-contribution arm
# (Crypt Ghast) above, since ``contribution`` is unset on this variant.
@pytest.mark.parametrize(
    "name",
    [
        "Mirari's Wake",  # land tap -> match-type doubler
        "Zendikar Resurgent",  # land tap -> match-type doubler
        "Vorinclex, Voice of Hunger",  # land tap -> match-type doubler
        "Nikya of the Old Ways",  # land tap -> match-type doubler
        "Kinnan, Bonder Prodigy",  # NONLAND permanent tap
        "Roxanne, Starfall Savant",  # artifact TOKEN tap
        "Sasaya's Essence",  # per-other-namesake-land scaling variant
    ],
)
def test_mana_amplifier_trigger_event_mana_type(name):
    """The TapsForMana trigger's ``Mana`` effect ``produced`` tag
    ``TriggerEventManaType`` is a doubler regardless of the watched
    producer's card type (land / nonland permanent / token) — CR 106.4."""
    assert ("mana_amplifier", "you", "") in _idents(name)


def test_mana_amplifier_double_mana_pool():
    """Doubling Cube's "{3}, {T}: Double the amount of each type of unspent
    mana you have" is a whole-card ``double_quantity`` (``Double`` effect,
    any origin — CR 106.4) whose ``target_kind`` is ``ManaPool``, mirroring
    the sibling ``life_total_set`` / counter-doubling ``Double`` reads."""
    assert ("mana_amplifier", "you", "") in _idents("Doubling Cube")


def test_mana_amplifier_dork_support_word_mirror():
    """Raggadragga, Goreguts Boss's "Each creature you control with a mana
    ability gets +2/+2" is a filtered team-pump (CR 605) phase's static
    parser cannot express (Unimplemented residue, no filter node to recover
    structurally) — last-resort word mirror, corpus-verified singleton
    (the only commander-legal card with the literal singular phrase "with a
    mana ability"; Power Sink's "lands with mana abilities" is the plural,
    unrelated tax-effect form)."""
    assert ("mana_amplifier", "you", "") in _idents("Raggadragga, Goreguts Boss")


# ADR-0038 W3 batch 2 unit 1 — beyond-legacy gains: SYMMETRIC "whenever a
# player taps a land for mana, that player adds one mana of any type that
# land produced" doublers. The legacy regex's ``add (?:an additional|...)``
# alternation requires the literal imperative "add", so third-person "adds"
# (the "that player adds" phrasing every symmetric doubler uses) never
# matched — an incidental legacy gap, not a deliberate any-vs-you policy
# (Gauntlet of Might / Gauntlet of Power / Vernal Bloom / Nyxbloom Ancient
# are the SAME symmetric-or-controller-scoped shape and were already
# pre-existing crosswalk-only gains before this batch). CR 106.4 doublers
# are doublers regardless of who benefits; the signal's "you" scope (matching
# every other mana_amplifier arm) reads "you get build-around value from
# having this doubler in play", not "only you benefit".
@pytest.mark.parametrize(
    "name",
    [
        "Mana Flare",
        "Heartbeat of Spring",
        "Dictate of Karametra",
        "Zhur-Taa Ancient",
        "Lavaleaper",  # basic lands only, still the same produced tag
        "Overabundance",  # doubler + self-damage rider, doubler arm alone gates
        "Winter's Night",  # doubler + opponent no-untap rider
        "Barbflare Gremlin",  # doubler conditional on Barbflare being tapped
        "Gauntlet of Might",  # pre-existing (Additional-contribution arm)
        "Gauntlet of Power",  # pre-existing (Additional-contribution arm)
        "Vernal Bloom",  # pre-existing (Additional-contribution arm)
        "Nyxbloom Ancient",  # pre-existing (Multiply x3 replacement arm)
    ],
)
def test_mana_amplifier_symmetric_beyond_legacy_gain(name):
    """Symmetric / any-controller mana doublers fire mana_amplifier — a
    genuine beyond-legacy recall gain, not an over-fire (CR 106.4)."""
    assert ("mana_amplifier", "you", "") in _idents(name)


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Burgeoning", True),  # put a land from HAND onto the battlefield
        ("Elvish Rejuvenator", True),  # Dig destination Battlefield, Land
        ("Sneak Attack", False),  # a CREATURE cheat → cheat_into_play
    ],
)
def test_extra_land_drop_zone_and_type_gates(name, should_fire):
    """extra_land_drop fires on a land PUT into play (CR 305.4 — a put, not a
    play); a dig-to-hand and a creature cheat stay out (checklist #2/#4)."""
    assert (("extra_land_drop", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    "name",
    [
        "Aminatou's Augury",  # synth: land put buried in an exile_top raw
        "Averna, the Chaos Bloom",  # synth: cascade reanimate, no Land filter
        "Journey to the Lost City",  # synth: dropped d20-branch put
        "Bonny Pall, Clearcutter",  # synth: "hand or graveyard" disjunction
        "Dread Tiller",  # synth: "hand or graveyard" disjunction
        "Riveteers Confluence",  # synth: modal "hand or graveyard" disjunction
    ],
)
def test_extra_land_drop_idiom_bridge_synthesis(name):
    """ADR-0037/0038 synthesis: the YOUR "put a land card from your hand/
    among them/among those cards/among the exiled cards ... onto the
    battlefield" idiom (CR 305.4/720) phase leaves wholly or partially
    unstructured — a cascade-from-exile reanimate with no Land filter
    (Averna), a land put buried inside an exile/dropped-branch raw
    (Aminatou's Augury, Journey to the Lost City), or a "from hand OR
    graveyard" disjunction that defeats phase's controller pin on an
    otherwise-typed ChangeZone (Bonny Pall, Dread Tiller, Riveteers
    Confluence — controller=None, no InZone property).
    ``tree_synthesis._arm_extra_land_drop`` mirrors the OLD-IR
    ``_recover_extra_land_drop`` idiom-scan byte-for-byte."""
    assert ("extra_land_drop", "you", "") in _idents(name)


def test_extra_land_drop_planar_genesis_now_fires():
    """Planar Genesis's own typed Dig is destination=Hand (a card-
    selection effect, correctly excluded by the structural arm), but its
    "you may put a land card from among them onto the battlefield tapped"
    modal branch is a GENUINE extra land drop (CR 305.4) legacy's own
    regex-bridge already recognized — the idiom-bridge synthesis arm now
    recovers it too (a corrected classification, not a new over-fire: this
    key's corpus crosswalk-vs-old-IR measurement went from live_only=7 to
    live_only=0 with Planar Genesis in the "both" set)."""
    assert ("extra_land_drop", "you", "") in _idents("Planar Genesis")


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Mana Flare", True),  # "that player adds" — TriggeringPlayer recipient
        ("Magus of the Vineyard", True),  # each player's upkeep — ScopedPlayer
        ("Sol Ring", False),  # controller-only ramp, no recipient
        ("Crypt Ghast", False),  # YOUR additional mana — not a group gift
    ],
)
def test_group_mana_recipient_direction(name, should_fire):
    """group_mana reads the Mana effect's typed RECIPIENT (CR 106.4) — the
    non-controller direction the old lossy IR dropped to raw (checklist #5)."""
    assert (("group_mana", "each", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Shamanic Revelation", True),  # draw for each creature — ObjectCount
        ("Braingeyser", False),  # draw X — Ref→Variable, the cast cost
        ("Tamiyo's Logbook", False),  # fixed draw; for-each is a cost rider
    ],
)
def test_draw_for_each_scaling_gate(name, should_fire):
    """draw_for_each admits a board-count scaler and rejects bare X-draws and
    fixed draws whose for-each lives in a sibling clause (CR 107.3,
    granularity a)."""
    assert (("draw_for_each", "you", "") in _idents(name)) is should_fire


# ── ADR-0038 W3 batch 6 (draw-etb-tokens cluster): draw_for_each widening ──
# (196 both / 17 live_only, down from 74 — NOT YET PROMOTED, see
# ``_draw_for_each``'s docstring for the full per-shape triage of what's
# still residual.)


def test_draw_for_each_local_tracked_count_tags():
    """:data:`_DRAW_FOR_EACH_TRACKED_TAGS` admits an UNAMBIGUOUS delayed/
    tracked count with no text gate — Syphon Mind's
    ``FilteredTrackedSetSize`` ("You draw a card for each card discarded
    this way" — the Draw itself lives on a description-less
    ``sub_ability``, recovered via the widened owning-UNIT description
    fallback), Change of Fortune's ``CardsDiscardedThisTurn``, Inspired
    Sphinx's ``PlayerCount`` ("for each opponent"). CR 107.3."""
    assert ("draw_for_each", "you", "") in _idents("Syphon Mind")
    assert ("draw_for_each", "you", "") in _idents("Change of Fortune")
    assert ("draw_for_each", "you", "") in _idents("Inspired Sphinx")


def test_draw_for_each_excludes_that_many_engine():
    """``EventContextAmount``/``PreviousEffectAmount`` are DELIBERATELY
    absent from :data:`_DRAW_FOR_EACH_TRACKED_TAGS` — Cold-Eyed Selkie's
    "Whenever this creature deals combat damage to a player, you may draw
    that many cards" shares the SAME qty tag as a genuine draw_for_each
    member (Struggle for Project Purity's "for each card drawn this way")
    but is a damage-scaled draw ENGINE, not a board-count scale; legacy
    does not tag it draw_for_each and the phrase gate (no "for each"/
    "equal to the number of" wording) correctly keeps it out."""
    assert "draw_for_each" not in _keys("Cold-Eyed Selkie")


def test_draw_for_each_where_x_is_phrasing_gain():
    """Beyond-legacy gain: Peer Past the Veil's "draw X cards, where X is
    the number of card types among cards in your graveyard" is a genuine
    CR 107.3 board-count scale legacy's regex misses — the deleted
    producer only recognized "for each"/"equal to the number of" wording,
    not "where X is the number of"."""
    assert ("draw_for_each", "you", "") in _idents("Peer Past the Veil")


def test_recovered_draw_reaches_draw_lanes():
    """ADR-0038 post-giants batch (CR 121.1, verified via rules-lookup
    this session): the "draw" recovery ALLOWLIST row — a computed-amount
    draw phase parks as one Unimplemented residue. Curse of Surveillance's
    "draw cards equal to the number of Curses attached to that player"
    (the class the salvage-trimmed first attempt at this row targeted) now
    reaches both the engine and the for-each lanes; Kumena's Awakening's
    each-player upkeep draw reaches the engine + group-hug reads. Blast
    radius at introduction: 6 changed cards corpus-wide, all adjudicated
    genuine; the Bladecoil/Grothama boundary pins that trimmed the first
    attempt hold (the seam guard + lane gates draw the line)."""
    idents = _idents("Curse of Surveillance")
    assert ("card_draw_engine", "you", "") in idents
    assert ("draw_for_each", "you", "") in idents
    kum = _idents("Kumena's Awakening")
    assert ("card_draw_engine", "you", "") in kum


# ── ADR-0038 W5 tails: draw_for_each reversed-order phrase + deep descent ──


@pytest.mark.parametrize(
    "name",
    [
        "Tempt with Bunnies",  # "For each opponent who does, you draw a card"
        "Braids, Arisen Nightmare",  # "For each opponent who doesn't, ... draw a card"
        "Mob Verdict",  # "For each vote you received, draw a card."
        "Hollow Marauder",  # "For each of those opponents who didn't ..., draw a card."
        "Bladecoil Serpent",  # "for each {U}{U} spent to cast it, draw a card."
        "Mutalith Vortex Beast",  # "For each flip you win, draw a card."
    ],
)
def test_draw_for_each_reversed_phrase_order(name):
    """The per-opponent modal "for each X, ... draw(s) a card" idiom puts
    the conditional AHEAD of the main clause (CR grammar) — the REVERSED
    word order the FORWARD-only phrase gate missed. Each of these carries
    a Fixed(1) Draw node with no scaling qty tag of its own; the raw text
    lives on the enclosing unit's own top-level description (the widened
    fallback), not a per-node wrapper. CR 107.3."""
    assert ("draw_for_each", "you", "") in _idents(name)


def test_draw_for_each_reversed_phrase_requires_card_object():
    """MANDATORY EXCLUSION: Truce's "For each card less than two a player
    draws this way, that player gains 2 life." would false-match the bare
    reversed alternative on "draws" as a BACK-REFERENCE to the EARLIER
    already-resolved Fixed(2) draw (feeding a LIFE GAIN, not a new scaling
    draw) — the object gate (``draws?`` must be immediately followed by a
    "card(s)" object) correctly excludes it; "draws this way" fails."""
    assert "draw_for_each" not in _keys("Truce")


def test_draw_for_each_vote_per_choice_descent():
    """Truth or Consequences' "You draw cards equal to the number of truth
    votes." lives on ``Vote.per_choice_effect[i].effect`` — a SEPARATE
    branch ``effect_concepts`` never reaches (same shape as the
    GrantTrigger descent above). CR 701.38 (Vote) / 107.3."""
    assert ("draw_for_each", "you", "") in _idents("Truth or Consequences")


def test_draw_for_each_fires_on_text_only_face_tree():
    """ADR-0038 W5b tail: Mouth // Feed's Aftermath back half "Feed" —
    "Draw a card for each creature you control with power 3 or greater."
    — has NO phase record at all (phase never emits aftermath second
    halves), so ``tree.units == ()`` (task #76's text-only face tree, the
    SAME shape ``lure_makers``'s Destined // Lead pin covers). No typed
    Draw node exists for the unit-based arms to walk, so this lane's
    OWN ``_DRAW_FOR_EACH_PHRASE_RE`` clause-scoped text gate — already
    trusted as a fallback when a typed Draw node's wrapper carries no
    grounding raw — runs over the whole (units-empty) face text instead.
    CR 121.1/107.3."""
    tree = _text_only_face_tree("Mouth // Feed", "Feed")
    assert tree is not None
    assert tree.units == ()  # zero typed substrate — text idioms only
    idents = {
        (s.key, s.scope, s.subject)
        for s in extract_crosswalk_signals(as_signal_tree(tree), keywords=frozenset())
    }
    assert ("draw_for_each", "you", "") in idents


# ── ADR-0038 W6 endgame: the final two live_only closures (0 remain) ────────


def test_draw_for_each_delayed_trigger_kept_fallback():
    """Vivien's Stampede's delayed-trigger Draw ("At the beginning of the
    next main phase this turn, draw a card for each player who was dealt
    combat damage this turn") carries NO raw text ANYWHERE in its tree —
    the ``CreateDelayedTrigger``'s own ``.effect`` wrapper, its wrapped
    trigger's description, and the inner ``S_effect`` wrapper are all
    ``None`` (confirmed via direct tree dump), so neither of
    ``scaling``'s two raw-text reads nor the structural qty-tag check
    finds anything (a bare ``Fixed(1)`` Draw). The card-level
    ``_kept(tree)`` last-resort read — gated STRICTLY to a structurally-
    confirmed CreateDelayedTrigger-wraps-an-unscaled-Draw shape, never a
    blind whole-oracle scan — is the only text source that can close it.
    CR 603.7 (delayed triggered abilities) / 107.3."""
    assert ("draw_for_each", "you", "") in _idents("Vivien's Stampede")


def test_draw_for_each_removecounter_previouseffectamount_positive_gate():
    """Nexus Mentality's "Remove all counters from target nonland
    permanent you control. Draw a card for each counter removed this
    way." is a plain ``sub_ability`` chain with no raw text on either
    node either — the SAME no-owner-text gap as Vivien's Stampede, just
    a bare ``sub_ability`` instead of a delayed trigger. A Draw whose
    ``count`` reads ``Ref(PreviousEffectAmount)`` stays OFF the shared
    ``_DRAW_FOR_EACH_TRACKED_TAGS`` set in general (Windfall's "draws
    cards equal to the GREATEST number ... discarded" wheel effect
    carries the exact same tag off a symmetric per-player Discard->Draw
    chain and is NOT a draw_for_each build-around — verified live,
    neither system fires it) — the POSITIVE gate on the immediately
    PRECEDING sibling's own tag (``RemoveCounter``) never reaches that
    Discard-wheel shape, whose preceding sibling is a ``Discard``. CR
    121.1 (counters) / 107.3 (scaling values)."""
    assert ("draw_for_each", "you", "") in _idents("Nexus Mentality")
    assert "draw_for_each" not in _keys("Windfall")


def test_recovered_draw_seam_guard_rejects_non_draw_senses():
    """The _NON_DRAW_SENSE seam guard (the exact trap that got the first
    "draw" row trimmed): Divine Intervention's "the game is a draw" is a
    game-result noun, not a CR 121.1 card draw — the recovery seam rejects
    it before any lane can see it, so the card fires NO draw lane."""
    assert not {k for k in _keys("Divine Intervention") if "draw" in k}


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Faithless Looting", True),  # self-loot (you discard)
        ("Dark Deal", True),  # symmetric each-player wheel — hits you too
        ("Mind Rot", False),  # targeted hand attack → opponent_discard
        ("The Eldest Reborn", False),  # saga "each opponent discards" mislabel
    ],
)
def test_discard_outlet_direction_gates(name, should_fire):
    """discard_outlet is SELF/symmetric loot fuel (CR 701.9): the wrapper
    player_scope read rejects the phase-mislabeled opponent-directed saga
    discard STRUCTURALLY (the live path needed two raw vetoes)."""
    assert (("discard_outlet", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    "name",
    [
        "Seismic Assault",  # bare top-level cost ("Discard a land card:")
        "Insolent Neonate",  # Composite leaf ("Discard a card, Sacrifice...")
        "Oriss, Samite Guardian",  # Grandeur "Discard another card named ~:"
    ],
)
def test_discard_outlet_cost_position_dominant_gap(name):
    """ADR-0038 W4 giants: the DOMINANT gap this key carried — "Discard a
    card: <effect>" is a COST, never surfacing through
    :meth:`AbilityUnit.effect_concepts` at all. :func:`_iter_discard_cost_nodes`
    finds a bare top-level ``Discard`` cost (Seismic Assault) and a leaf
    folded into a Composite activation cost (Insolent Neonate's
    "Discard a card, Sacrifice this creature:", Oriss's Grandeur
    "Discard another card named ~:" — phase parks the "named X" filter it
    can't structure as a SIBLING ``Unimplemented`` cost leaf, leaving the
    Discard leaf itself intact) equally (CR 602.1a — a cost is always paid
    by the activator)."""
    assert ("discard_outlet", "you", "") in _idents(name)


def test_discard_outlet_granted_ability_descent():
    """A GRANTED "Discard a card:" ability's own cost lives inside a
    static's ``GrantAbility.definition`` — invisible to the grantor's own
    top-level ``unit.costs`` walk. Hollowhead Sliver ("Sliver creatures you
    control have '{T}, Discard a card: Draw a card.'") and Mindlash Sliver
    ("All Slivers have '..., Sacrifice this permanent: Each player
    discards a card.'" — a granted SYMMETRIC wheel, the SAME "hits you too"
    reasoning as Dark Deal) both surface via the deep descent."""
    assert ("discard_outlet", "you", "") in _idents("Hollowhead Sliver")
    assert ("discard_outlet", "you", "") in _idents("Mindlash Sliver")


def test_discard_outlet_else_ability_effect_descent():
    """An EFFECT-position discard phase nests past
    ``effect_concepts``'s ``_EFFECT_CHILD_FIELDS`` reach — The Destined
    Thief's "draw a card, then discard a card. If you have a full party,
    instead draw three cards." models the base discard as a conditional
    REPLACEMENT's ``sub_ability.else_ability.effect`` (the "instead" arm
    replaces it with a bigger draw). The deep descent reaches it; CR
    701.8a."""
    assert ("discard_outlet", "you", "") in _idents("The Destined Thief")


def test_discard_outlet_alt_cast_cost_kept_mirror():
    """Kaervek's Spite's "as an additional cost to cast this spell, sacrifice
    all permanents you control and discard your hand" surfaces no typed
    ``Discard`` node; the byte-identical deleted SWEEP regex, run per-clause
    over the kept oracle, recovers it (CR 601.2f). Devastating Dreams' typed
    "discard X cards at random" is out: a random discard is no outlet (CR
    701.9b; Dan, 2026-10-10), so the mirror stays off it too."""
    assert ("discard_outlet", "you", "") in _idents("Kaervek's Spite")
    assert ("discard_outlet", "you", "") not in _idents("Devastating Dreams")


def test_discard_outlet_self_ref_cycling_excluded():
    """A ``self_ref`` COST leaf ("Discard THIS card:") is Cycling /
    Eternalize / Unearth-style alt-cost fodder, not an outlet — mirrors the
    old IR's cost-part split ("discardself" vs "discard") that keeps a
    pure-cycling card OUT. Krosan Tusker carries ONLY a cycling ability
    (``self_ref=True`` on its Discard cost leaf), so it must NOT fire."""
    assert "discard_outlet" not in _keys("Krosan Tusker")


def test_discard_outlet_wheel_effect_fidelity_gain():
    """Beyond-legacy gain: Wheel of Fortune's "Each player discards their
    hand, then draws seven cards" is a genuine symmetric wheel (CR
    701.8a — it hits YOU too, the exact "Dark Deal" shape this lane's own
    docstring names). The legacy flat-parsed IR's opponent-raw veto regex
    over-broadly matches the literal words "each"+"player"+"discards"
    (intended only for a mis-scoped "each OPPONENT discards" ETB) and
    incorrectly excludes it; the structural
    :func:`effect_owner_player_scope` read here correctly does NOT veto a
    symmetric ``All`` actor, so this fires where legacy doesn't (adjudicated
    a fidelity gain this session, left uncorrected)."""
    assert ("discard_outlet", "you", "") in _idents("Wheel of Fortune")


@pytest.mark.parametrize(
    "name",
    [
        "Torment of Hailfire",  # unless_pay: "unless that player discards"
        "Osseous Sticktwister",  # "each opponent may sacrifice OR discard": their choice
        "Mox Diamond",  # replacement MayCost decline-cost, not an outlet
    ],
)
def test_discard_outlet_skip_fields_shed(name):
    """MANDATORY SHED (recorded session adjudication, ADR-0038 W4 giants):
    :data:`_DISCARD_OUTLET_SKIP_FIELDS` (``unless_pay`` / ``branches`` /
    ``per_choice_effect`` / ``mode``) keeps three DIFFERENT-payer /
    ambiguous-chooser / non-discretionary shapes out, matching legacy
    (which reads none of them either): Torment of Hailfire's "each
    opponent loses 3 life unless that player discards" alt-cost payer is
    the effect's TARGET, not this ability's controller (the SAME
    ``unless_pay`` shape sacrifice_outlets deliberately excludes); K'un-Lun
    Warrior's "you may discard a card or sacrifice an artifact" modal
    ``ChooseOneOf`` shares its exact node shape with Osseous Sticktwister's
    "each opponent may sacrifice OR discard" (an opponent chooser
    :func:`effect_owner_player_scope` can't reach through — both stay out
    rather than risk the +60 crosswalk_only over-fire probed this session);
    Mox Diamond's "you may discard a land instead" is a replacement's
    decline-cost, not a discretionary value engine (CR 602.1a / 603.6)."""
    assert "discard_outlet" not in _keys(name)


def test_discard_outlet_reflexive_you_pay_gain():
    """K'un-Lun Warrior's "you may sacrifice an artifact or discard a card. If you
    do, draw a card" was shed above through v0.66.0 (a ``ChooseOneOf`` whose
    chooser the read couldn't tell from Osseous Sticktwister's opponent chooser).
    phase v0.86.0 parses the reflexive payment (CR 603.12) as an effect-role
    ``PayCost{cost: OneOf[Sacrifice(Artifact), Discard], payer: Controller}`` —
    the action the resolving ability lets YOU take, and the reflexive trigger
    fires on your taking it (CR 603.12), so the discard is a discretionary
    self-outlet and the lane serves it; Sticktwister's opponent-paid form stays
    out."""
    assert ("discard_outlet", "you", "") in _idents("K'un-Lun Warrior")


def test_discard_outlet_additional_generic_walk_gains():
    """The deep descent finds a ``Discard`` cost/effect node reachable
    through ANY untagged field, not just the specific shapes named above
    — two more beyond-legacy gains this session left uncorrected: The
    Infamous Cruelclaw's "cast that card by discarding a card rather than
    paying its mana cost" (an alternative CASTING cost, CR 601.2b, living
    on its own ``alt_ability_cost`` field — unambiguously paid by the
    caster) and Flubs, the Fool's "draw a card if you have no cards in
    hand. Otherwise, discard a card." (the SAME conditional-replacement
    ``else_ability`` shape as The Destined Thief, a second corpus
    instance)."""
    assert ("discard_outlet", "you", "") in _idents("The Infamous Cruelclaw")
    assert ("discard_outlet", "you", "") in _idents("Flubs, the Fool")


@pytest.mark.parametrize(
    "name",
    [
        "Timeline Inquiry",
        "Tainted Indulgence",
        "Waterbending Lesson",
        "Wonderscape Sage",
        "Oblivious Bookworm",
        "Breakthrough",
    ],
)
def test_discard_outlet_recovered_self_loot(name):
    """ADR-0038 post-giants batch (CR 701.8a, verified via rules-lookup
    this session): the giants wave's last discard_outlet class — "Draw N
    cards. Then discard a card unless <condition>." phrased as TWO
    sentences parks the whole tail as one Unimplemented residue — is now
    recovered by the "discard" ALLOWLIST row; the lane's recovered-node
    direction gate (raw reject-list) admits the bare self imperative.
    Breakthrough's "discard the rest" is the plain one-sentence sibling.
    These also fire discard_makers (a draw + discard in the same unit is
    the loot contract) — a beyond-legacy gain class on that promoted
    lane, adjudicated genuine."""
    assert ("discard_outlet", "you", "") in _idents(name)
    assert ("discard_outlet", "you", "") in _idents("Katara, Seeking Revenge")


@pytest.mark.parametrize("name", ["Nebuchadnezzar", "Bladecoil Serpent"])
def test_discard_outlet_recovered_direction_gate_excludes_opponent(name):
    """The recovered-node direction gate (ADR-0038 post-giants batch): a
    recovered discard's raw is a TRUNCATED clause, so an opponent-directed
    discard can LOOK imperative — Nebuchadnezzar's "discard all cards with
    that name revealed this way" lost its "Target opponent reveals ..."
    subject to the clause split; Bladecoil Serpent's "each opponent
    discards a card" carries it inline. Neither is a self-loot outlet
    (CR 701.8a's discard actor is the affected player, not you)."""
    assert "discard_outlet" not in _keys(name)


def test_discard_outlet_recovered_symmetric_wheel_included():
    """Noxious Vapors ("Each player ... discards all other nonland
    cards") through the recovered path: a SYMMETRIC discard hits you too
    — the Dark Deal wheel precedent — so it IS an outlet (and an
    opponent_discard member, both)."""
    idents = _idents("Noxious Vapors")
    assert ("discard_outlet", "you", "") in idents


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Wrath of God", True),  # DestroyAll creatures
        ("Blasphemous Act", True),  # DamageAll creatures
        ("Merciless Eviction", True),  # mass exile (ChangeZoneAll → Exile)
        ("Languish", True),  # negative PumpAll — typed -4/-4 (structural)
        ("Armageddon", False),  # destroy all LANDS → land_destruction
        # each player sacrifices all creatures they control (the coordinator's
        # G152); its graveyard-zone mass exile is GY recursion, no wipe
        ("Living Death", True),
        ("Knight of Valor", False),  # flanking template — one combat's blocker
        ("Baneblade Scoundrel", False),  # becomes-blocked -1/-1 — not a board
        ("Toxic Deluge", True),  # dynamic PumpAll -X/-X (Variable, not Fixed)
        ("Tragic Arrogance", True),  # ChooseAndSacrificeRest, Non:Land filter
        ("Cataclysm", True),  # ChooseAndSacrificeRest, bare Permanent filter
        ("Massacre Wurm", True),  # one-sided one-shot -2/-2 (CR 704.5f)
    ],
)
def test_mass_removal_arms_and_gates(name, should_fire):
    """mass_removal fires on the typed wipes and excludes the land-only sweep
    and a combat-only shrink (CR 115.10 / 406, checklist #2)."""
    assert (("mass_removal", "you", "") in _idents(name)) is should_fire


def test_mass_removal_dynamic_debuff_reads_variable_sign():
    """Toxic Deluge's ``-X/-X`` is a phase ``Variable`` toughness node (the
    magnitude is unknown at parse time), not a ``Fixed`` one — the mass-debuff
    arm's :func:`negative_pt_field` reads the Variable string's sign, not
    just a Fixed int (CR 704.5f: toughness 0 or less dies regardless of
    whether the shrink is a literal number or an X)."""
    from mtg_utils._card_ir.crosswalk import tag_of

    tree = _tree("Toxic Deluge")
    pump = next(c for c in tree.effect_concepts("pump"))
    assert tag_of(getattr(pump.node, "toughness", None)) == "Variable"
    assert ("mass_removal", "you", "") in _idents("Toxic Deluge")


def test_mass_removal_choose_and_sacrifice_rest_is_sacrifice_not_destroy():
    """Tragic Arrogance / Cataclysm's ``ChooseAndSacrificeRest`` is a
    SACRIFICE (CR 701.21a — the permanent's OWN controller moves it to the
    graveyard), a distinct verb from DESTROY (CR 701.8), but the same
    "clears the battlefield" shape as the other three mass_removal arms —
    corpus-exhaustive (8 commander-legal cards carry the tag; every one is a
    genuine symmetric sweep, never a single-player grab)."""
    assert ("mass_removal", "you", "") in _idents("Tragic Arrogance")
    assert ("mass_removal", "you", "") in _idents("Cataclysm")


def test_mass_removal_reads_a_one_sided_shrink():
    """Massacre Wurm's -2/-2 is scoped to OPPONENTS' creatures only
    (``controller="Opponent"`` on the PumpAll filter): a creature at 0
    toughness dies (CR 704.5f), so it sweeps the opponents' board as a
    one-sided DestroyAll does, and it stays a debuff too. A continuous
    shrink (Elesh Norn, Grand Cenobite) is ``population_shrink``'s alone."""
    assert ("mass_removal", "you", "") in _idents("Massacre Wurm")
    assert ("debuff_makers", "any", "") in _idents("Massacre Wurm")
    assert "mass_removal" not in _keys("Elesh Norn, Grand Cenobite")


def test_mass_removal_combat_debuff_vetoes():
    """A flanking-style -1/-1 hits one combat's blockers, never the board
    (CR 702.25a): the mass effect's filter names the creatures blocking its
    source (``BlockingSource`` — Knight of Valor's activated shrink, Baneblade
    Scoundrel's trigger). The combat payoff itself still reads
    (blocked_matters)."""
    assert "mass_removal" not in _keys("Knight of Valor")
    assert "mass_removal" not in _keys("Baneblade Scoundrel")
    assert "blocked_matters" in _keys("Baneblade Scoundrel")
    assert "blocked_matters" in _keys("Knight of Valor")


def test_mass_removal_languish_negative_amount_is_typed():
    """The substrate carries Languish's -4/-4 as a typed Fixed(-4) PumpAll —
    the live raw-only debuff arm reads structurally here (fidelity gain)."""
    from mtg_utils._card_ir.crosswalk import pump_is_negative

    tree = _tree("Languish")
    pump = next(c for c in tree.effect_concepts("pump"))
    assert pump_is_negative(pump.node)


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Evacuation", True),  # BounceAll creatures
        ("Devastation Tide", True),  # BounceAll nonland permanents
        ("Boomerang", False),  # single-target Bounce → bounce_tempo
        ("Denizen of the Deep", False),  # returns YOUR other creatures: a drawback
        # base mode targeted; the overloaded sweep is read off it (CR 702.96a,
        # ``crosswalk.overload_sweep``)
        ("Cyclonic Rift", True),
    ],
)
def test_mass_bounce_mass_gate(name, should_fire):
    """mass_bounce fires on a board sweep (CR 115.10): a BounceAll, or an
    overload spell's targeted bounce (phase types only the base mode, its
    intended shape: ``test_overload_sweep_is_read_from_the_base_mode``)."""
    assert (("mass_bounce", "any", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Swords to Plowshares", True),  # single-target exile removal
        ("Path to Exile", True),  # sibling put is a DIFFERENT card (Any)
        ("Cloudshift", False),  # exiles YOUR OWN (blink)
        ("Eldrazi Displacer", False),  # sibling TrackedSet return (blink)
        ("Bojuka Bog", False),  # graveyard-zone exile (GY hate)
        ("Merciless Eviction", False),  # mass exile → mass_removal
    ],
)
def test_exile_removal_vetoes(name, should_fire):
    """exile_removal keeps the genuine one-way single-target exile (CR 406.1 /
    115.1) and vetoes blink (own/returned object, checklist #9), graveyard
    zones (checklist #2), and the mass form."""
    assert (("exile_removal", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Avenger of Zendikar", True),  # a token for each land you control
        ("Wilderness Elemental", False),  # scales with OPPONENT lands
        ("Pallimud", False),  # chosen player's lands (SourceChosenPlayer)
    ],
)
def test_lands_matter_controller_gate(name, should_fire):
    """lands_matter reads the count operand's Land population, controller-
    gated (checklist #6 — proactive vs the live ungated arm): an opponent-
    lands punisher is not a your-lands build-around."""
    assert (("lands_matter", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "ident"),
    [
        ("Jolene, the Plunder Queen", ("treasure_matters", "you", "")),  # cost
        ("Wedding Security", ("blood_matters", "you", "")),  # effect
    ],
)
def test_resource_token_sac_payoffs(name, ident):
    """The sacrifice-PAYOFF half of the Treasure/Blood lanes (CR 111.10 /
    701.21, role-split per ADR-0034): a sacrifice effect (Wedding Security)
    or a Composite-nested sacrifice cost (Jolene)."""
    assert ident in _idents(name)


def test_resource_token_matters_role_split():
    """A pure MAKER (Dockside's Treasures; Ceremonial Knife's Blood) fires
    the *_makers lane and never the sacrifice payoff (checklist #4). (Voldaren
    Bloodcaster also watches its Blood — "whenever you create a Blood token, if
    you control five or more" — so it is both, see
    ``test_typed_token_payoff_carries_its_subject``.)"""
    assert "treasure_matters" not in _keys("Dockside Extortionist")
    assert "blood_makers" in _keys("Ceremonial Knife")
    assert "blood_matters" not in _keys("Ceremonial Knife")


def test_resource_token_matters_excludes_non_token_sac():
    """A generic creature sac outlet (Ashnod's Altar) names no Treasure/Blood
    subtype — no resource payoff."""
    keys = _keys("Ashnod's Altar")
    assert "treasure_matters" not in keys
    assert "blood_matters" not in keys


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Glorious Anthem", True),  # generic +1/+1 team anthem
        ("Goblin King", True),  # subtyped "Other Goblins get +1/+1"
        ("Virulent Plague", False),  # -2/-2 hoser — negative values
        ("Shivan Dragon", False),  # activated self firebreathing, not static
    ],
)
def test_anthem_static_group_and_sign_gates(name, should_fire):
    """anthem_static fires a STATIC non-negative +N/+N over a creature group
    (CR 604.3 / 613.4 7c); a debuff and an activated self-pump stay out.
    The subject segment carries the group's single-subtype scope when one
    exists (Goblin King — the pair ledger's scoped_subject_gate reads it),
    "" for a generic team anthem."""
    fired = any(
        key == "anthem_static" and scope == "you"
        for key, scope, _subject in _idents(name)
    )
    assert fired is should_fire


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Craterhoof Behemoth", True),  # +X/+X for each creature you control
        ("Commander's Insignia", True),  # commander-cast count anthem
        ("Shivan Dragon", False),  # fixed +1/+0 firebreathing
        ("Grim Hireling", False),  # -X/-X — a bare X (Variable), not a scale
    ],
)
def test_scaling_pump_gate(name, should_fire):
    """scaling_pump admits a board-count +X/+X (typed dynamic P/T mods) and
    rejects fixed pumps and bare-X activations (CR 107.3, split-lane #4)."""
    assert (("scaling_pump", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 3: an Aggregate (Max) qty tag — "the greatest
        # <property> among <population>" is a board-state-driven scaler by
        # construction (CR 107.3), the same category as a bare count.
        "Carrion Grub",  # +X/+0, greatest power among graveyard creatures
        "Emissary Escort",  # +X/+0, greatest mana value among other artifacts
        # A Sum of TWO separate board counts (Ref(ObjectCount) +
        # Ref(ZoneCardCount)) — ``ref_count_qty`` never reaches a ``Sum``'s
        # per-expr list; checked per-expr, any scaling member qualifies.
        "Cid, Timeless Artificer",
        "Desmond Miles",
        # A count condition too complex for phase to structure at all
        # (CR 107.3) degrades the modification to a flat literal ``value``
        # indistinguishable, node-shape-wise, from a genuine fixed anthem —
        # the node's OWN description ("for each"/"equal to the number of")
        # is the only surviving residue.
        "Strata Scythe",  # for each land w/ the same name as the exiled card
        "Nyxathid",  # -1/-1 for each card in the chosen player's hand
        # A token's own self-pump nested two hops deep through a granted
        # ability (``GrantAbility``/``GrantStaticAbility``.definition) —
        # ``iter_mod_sites`` never descends into a modification's OWN
        # ``definition`` field; re-rooted via the generic deep walk (the
        # same ``GrantAbility.definition`` descent
        # ``has_structural_power_tap_engine`` establishes).
        "Urza's Saga",  # Saga chapter grants a Construct-token pump ability
        "Sound the Call",  # token's own GrantStaticAbility pump
        "Iron Man Armor",  # becomes-a-creature GrantStaticAbility pump
        "Dollhouse of Horrors",  # CopyTokenOf additional_modifications
        # An Aggregate value on a plain (non-Pump/PumpAll) AddDynamicPower
        # continuous mod (a Living Weapon Equipment's own stat line).
        "Tangleweave Armor",  # greatest mana value among your commanders
        # Minn's created Illusion token's OWN static (reached directly,
        # no GrantAbility hop — the plain nested-static_abilities path).
        "Minn, Wily Illusionist",
    ],
)
def test_scaling_pump_recovered_dynamic_shapes(name):
    """ADR-0038 W3 batch 3 (CR 107.3 / 613.4c): scaling_pump recovers the
    Aggregate/Sum/GrantAbility-nested/degraded-literal dynamic P/T shapes
    the base ``ref_count_qty``/tag-set gate missed. Verified against the
    real Card IR this session; each card's phase records are stored in
    the card snapshot."""
    assert ("scaling_pump", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 3 — a ``PumpAll`` mass anthem whose power/
        # toughness is ``Quantity``-wrapped (``T_power__Quantity(value=
        # Ref(...))``) was previously silently under-served: the base gate
        # read ``ref_count_qty`` directly on the unwrapped field, which
        # never matched a ``Quantity`` node, so a genuine board-count mass
        # anthem read as if fixed. Adjudicated GAIN beyond the legacy Card
        # IR (``old_ir_for``'s separate, lossier pipeline structurally
        # drops the "pump" effect's ``amount`` for these entirely — CR
        # 107.3 confirms each is a genuine board-count scaler regardless).
        "Alistair, the Brigadier",  # +X/+X, historic permanents you control
        "Cloudkill",  # -X/-X, greatest mana value of a commander you own
        "Jazal Goldmane",  # attacking creatures +X/+X, # of attackers
    ],
)
def test_scaling_pump_pumpall_quantity_unwrap_gain(name):
    """ADR-0038 W3 batch 3: the ``PumpAll`` ``Quantity``-unwrap fix (CR
    107.3) is an adjudicated GAIN beyond the legacy Card IR's own blind
    spot for these mass-anthem shapes — verified structurally correct
    against the real Card IR this session."""
    assert ("scaling_pump", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 4 (PROMOTED): the single-target ``Pump`` tag
        # (Goblin Piledriver's "+2/+0 ... for each other attacking Goblin")
        # is the SAME CR 107.3 / 613.4c board-count scaler as a mass
        # ``PumpAll`` — these are the 5 originally-live_only cards this
        # key's promotion recovers, one per required-widening reason.
        "Embiggen",  # ObjectTypelineComponentCount widening (target's own
        # supertype/type/subtype count — CR 205.1)
        "Gold Rush",  # Typed target, ObjectCount (Treasures) — already-
        # accepted qty tag, needed only the Pump-tag admit
        "Gran Pulse Ochu",  # ZoneCardCount widening (own graveyard)
        "Ral's Staticaster",  # ZoneCardCount widening (own hand)
        "Sunbathing Rootwalla",  # SelfRef, BasicLandTypeCount (Domain) —
        # already-accepted qty tag, needed only the Pump-tag admit
    ],
)
def test_scaling_pump_single_target_recovered(name):
    """ADR-0038 W3 batch 4 (CR 107.3, 613.4c): re-admitting the single-
    target ``Pump`` tag (alongside ``PumpAll``) in ``_pump_scaling_lanes``,
    plus widening ``_SCALING_QTY_TAGS`` with ``ZoneCardCount`` and
    ``ObjectTypelineComponentCount``, recovers every one of the 5 genuine
    legacy-recognized members this key was residual over. 0 genuine members
    lost vs a live corpus re-measure this session."""
    assert ("scaling_pump", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 4 — representative BEYOND-LEGACY gains, one per
        # accepted single-target-Pump sub-shape (every sub-shape in the
        # ~130-card corpus was read + classified this session; the target
        # tag never gates ``scaling_pump`` — see docstring).
        "Goblin Piledriver",  # SelfRef firebreather, tribal ObjectCount
        "Herald of Amity",  # Typed target-creature grant, Aura ObjectCount
        "General Marhault Elsdragon",  # TriggeringSource team-enabler
        # ("whenever a creature you control becomes blocked, IT gets...")
        "Growth Cycle",  # ParentTarget same-object chain ("Target creature
        # gets +3/+3... It gets an additional +2/+2 for each...")
        "Dark Salvation",  # phase mis-tags ``target=Player`` (the pump's
        # qty scope is "that player['s Zombies]", not the actual target
        # creature) — the lane never gates on ``target``, so this still
        # fires correctly regardless of the position-relative mistag.
        "Bonehoard",  # ZoneCardCount widening via the mod-site path (all
        # graveyards' creature cards) — a Living Weapon Equipment's own
        # continuous ``AddDynamicPower``/``AddDynamicToughness``.
        "Knight of the Reliquary",  # ZoneCardCount widening (own graveyard
        # land cards), a creature's own static self-pump.
        "Wight of Precinct Six",  # ZoneCardCount widening (opponents'
        # graveyards' creature cards).
    ],
)
def test_scaling_pump_single_target_subshapes(name):
    """ADR-0038 W3 batch 4: every single-target-Pump sub-shape (by phase's
    ``target`` tag: SelfRef / Typed / TriggeringSource / ParentTarget /
    Player) fires ``scaling_pump`` — no card-count/target-type veto
    separates a genuine class here (tried and rejected this session; the
    boundary is the qty TAG, not the counted population or the target
    shape). CR 107.3, 613.4c."""
    assert ("scaling_pump", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        "Giant Growth",  # single-target Pump, FIXED +3/+3 — Typed target,
        # no qty tag at all; never scales regardless of the tag widening.
        "Mana-Charged Dragon",  # single-target Pump, SelfRef target, bare-X
        # ("mana paid this way" — Variable) qty; a cost/choice echo stays
        # excluded even for a single-target Pump (split-lane #4).
    ],
)
def test_scaling_pump_single_target_still_excludes_non_scaling(name):
    """ADR-0038 W3 batch 4 guard: admitting the single-target ``Pump`` tag
    does not admit a FIXED pump or a bare-X cost-echo — ``_is_scaling_count``
    still gates both (CR 107.3)."""
    assert "scaling_pump" not in _keys(name)


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Commander's Insignia", True),  # creatures YOU control team anthem
        ("Craterhoof Behemoth", True),  # one-shot team scaling anthem
        ("Coat of Arms", False),  # symmetric "each creature" — controller any
        ("Shivan Dragon", False),  # single-target self pump
        # ADR-0038 W3 batch 4: a genuine scaling single-target Pump is
        # NEVER a count_anthem, however it scales — that stays PumpAll-only
        # (checklist #6, re-confirmed post the single-target Pump admit).
        ("Goblin Piledriver", False),
        ("Herald of Amity", False),
    ],
)
def test_count_anthem_team_subject_gate(name, should_fire):
    """count_anthem is the TEAM-subject subset of scaling_pump: a generic
    creatures-you-control affected filter (checklist #6 — a symmetric global
    is not a your-team anthem)."""
    assert (("count_anthem", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Shivan Dragon", True),  # {R}: +1/+0 firebreather (Pump SelfRef)
        ("Walking Ballista", True),  # {4}: put a +1/+1 counter on SELF
        ("Glorious Anthem", False),  # static team anthem, not activated
        ("Grim Hireling", False),  # activated pump of a TARGET creature
    ],
)
def test_self_pump_activated_self_anchor(name, should_fire):
    """``self_boost|you|activated`` fires the activated SELF pump / self +1/+1
    placement (the mana-sink shape, CR 122.1a; it replaced self_pump, ADR-0065);
    statics and target-pumps stay out."""
    assert (("self_boost", "you", "activated") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Always Watching", True),  # nontoken creatures you control: vigilance
        ("Akroma's Memorial", True),  # broad evergreen union grant
        ("Craterhoof Behemoth", True),  # one-shot team "gain trample"
        ("Goblin King", False),  # tribal (subtyped) grant → type_matters
        ("Grizzly Bears", False),  # no grant at all
        # "creatures and planeswalkers you control": the whole team and more
        ("Sorin, Vengeful Bloodlord", True),
        ("Thopter Engineer", False),  # artifact creatures: a card-type subset
        ("Glorious Anthem", True),  # a static anthem over the whole team
        ("Tempered Steel", False),  # an artifact-creature anthem
        ("Honor of the Pure", False),  # a colour anthem
        ("Bad Moon", False),  # everyone's black creatures
    ],
)
def test_team_boost_or_grant_generic_team_gate(name, should_fire):
    """team_boost_or_grant fires an evergreen keyword granted to, or a static anthem over,
    your GENERIC creature board (CR 604.3 / 702); a tribal, card-type or colour
    narrowing fails the gate (checklist #6)."""
    assert (("team_boost_or_grant", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        ("Sneak Attack", {"Creature"}),  # creature from hand
        ("Elvish Piper", {"Creature"}),  # creature from hand (activated)
        ("Bribery", {"Creature"}),  # from an OPPONENT's library — still your cheat
        ("Burgeoning", set()),  # a LAND put → extra_land_drop
        ("Leyline of Anticipation", set()),  # opening-hand BeginGame setup
        # phase drops "basic land" to filter Any — no type evidence, no guess
        # (a supplement-fixable parse drop, reported for adjudication):
        ("Planar Engineering", set()),
        # the punished player's compensation fetch (ParentTargetController):
        ("Settle the Wreckage", set()),
    ],
)
def test_cheat_into_play_gates(name, subjects):
    """cheat_into_play fires the non-land Hand/Library→Battlefield put (CR
    110.2 / 400.7); the land carve-out and the typed BeginGame opening-hand
    kind stay out (checklist #2/#4)."""
    assert _cheat_subjects_of(name) == subjects


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Light Up the Stage", True),  # ExileTop + PlayFromExile grant
        ("Act on Impulse", True),
        ("Etali, Primal Storm", True),  # ExileTop + CastFromZone sibling
        ("Bolas's Citadel", False),  # ONGOING static → play_from_top
        ("Aloe Alchemist", False),  # Plotted grant, no ExileTop — plot only
        ("Gonti, Night Minister", False),  # opponent-library theft engine
    ],
)
def test_impulse_top_play_sibling_pair(name, should_fire):
    """impulse_top_play needs the exile-the-top + play-permission SIBLING pair
    in one non-static unit (CR 601.3b, granularity a); the ongoing static
    permission is the disjoint play_from_top lane (checklist #3)."""
    assert (("impulse_top_play", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Bolas's Citadel", True),  # TopOfLibraryCastPermission static mode
        ("Future Sight", True),
        ("Light Up the Stage", False),  # one-shot impulse, not ongoing
        ("Capricious Sliver", False),  # granted impulse trigger (Continuous)
    ],
)
def test_play_from_top_static_mode(name, should_fire):
    """play_from_top reads phase's dedicated TopOfLibraryCastPermission static
    mode (CR 116 / 601.3b) — the granted-impulse static (Capricious Sliver)
    carries a different mode and stays out structurally (no raw veto
    needed)."""
    assert (("play_from_top", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Bioshift", True),  # MoveCounters counter_type P1P1
        ("Walking Ballista", True),  # remove-as-COST {OfType: P1P1}
        ("Carnifex Demon", True),  # Composite cost, {OfType: M1M1}
        ("Tangle Wire", False),  # fade-counter remove — kind gate
        ("Power Conduit", False),  # kindless {Any} remove — not p1p1/m1m1
    ],
)
def test_counter_manipulation_kind_gate(name, should_fire):
    """counter_manipulation fires the +1/+1 / -1/-1 move-or-remove (CR 122.1 /
    122.6), including the remove-as-cost read through Composite nesting; the
    kind gate keeps fade/charge/kindless spends out (split-lane #4)."""
    assert (("counter_manipulation", "you", "") in _idents(name)) is should_fire


# ── batch 9: discard/draw payoffs, death loops, engines, library-top, grants ─


def test_discard_matters_cycle_is_discard():
    """CR 702.29a: cycling IS a discard — Archfiend of Ifnir's
    ``CycledOrDiscarded`` trigger fires discard_matters (watcher not the
    opponent)."""
    assert ("discard_matters", "you", "") in _idents("Archfiend of Ifnir")


def test_discard_matters_opponent_watcher_routes_to_opponent_discard():
    """Megrim watches the OPPONENT's discard (``valid_card`` controller
    Opponent — checklist #5: the recipient node, never the mislabeled
    trigger_scope) → the disjoint opponent_discard punisher lane, never
    discard_matters."""
    assert "discard_matters" not in _keys("Megrim")
    assert ("opponent_discard", "opponents", "") in _idents("Megrim")


def test_discard_matters_excludes_loot_outlet():
    """Careful Study is a loot OUTLET (draw+discard effects, no Discarded
    trigger) — discard_makers, never the payoff lane."""
    keys = _keys("Careful Study")
    assert "discard_matters" not in keys
    assert "discard_makers" in keys


@pytest.mark.parametrize("name", ["Nekusar, the Mindrazer", "Underworld Dreams"])
def test_opponent_draw_matters_fires(name):
    """A ``Drawn`` trigger watching the opponents (CR 121.1) fires the
    wheel-punisher lane, scope "opponents"."""
    assert ("opponent_draw_matters", "opponents", "") in _idents(name)


def test_opponent_draw_matters_disjoint_from_draw_matters():
    """Niv-Mizzet, Parun watches YOUR draws → draw_matters only; the two
    scope-gated lanes stay set-disjoint."""
    assert "opponent_draw_matters" not in _keys("Niv-Mizzet, Parun")
    assert ("draw_matters", "you", "") in _idents("Niv-Mizzet, Parun")
    assert "draw_matters" not in _keys("Underworld Dreams")


@pytest.mark.parametrize("name", ["Solemn Simulacrum", "Kokusho, the Evening Star"])
def test_self_death_payoff_fires(name):
    """A SelfRef dies trigger with a recognized payoff (Solemn's draw,
    Kokusho's drain — CR 700.4 / 603.6c) fires self_death_payoff."""
    assert ("self_death_payoff", "you", "") in _idents(name)


def test_self_death_payoff_excludes_aristocrats_and_self_return():
    """Blood Artist's subject-bearing watcher is death_matters (the
    aristocrats lane); Kitchen Finks' dies unit carries only the persist
    SELF-RETURN (→ dies_recursion), not a death VALUE payoff."""
    assert "self_death_payoff" not in _keys("Blood Artist")
    assert "self_death_payoff" not in _keys("Kitchen Finks")


def test_self_death_payoff_excludes_shuffle_back_protection():
    """Kozilek's "put into a graveyard from anywhere → shuffle that
    graveyard into its owner's library" is self-preservation (a dies-to-
    Library move), never a death VALUE payoff."""
    assert "self_death_payoff" not in _keys("Kozilek, Butcher of Truth")


@pytest.mark.parametrize("name", ["Young Wolf", "Kitchen Finks", "Feign Death"])
def test_dies_recursion_structural(name):
    """The dies-self-return shape (CR 702.93a undying / 702.79a persist)
    fires dies_recursion: the bearers parse to the literal dies-return
    trigger (Young Wolf, Kitchen Finks) and the GRANT form walks the
    GrantTrigger subtree (Feign Death)."""
    assert ("dies_recursion", "you", "") in _idents(name)


def test_dies_recursion_excludes_value_payoff_and_reanimate():
    """Solemn Simulacrum's dies-draw has no self-return (→
    self_death_payoff); Reanimate returns OTHERS from a graveyard (→
    creature_recursion/reanimator), never dies_recursion."""
    assert "dies_recursion" not in _keys("Solemn Simulacrum")
    assert "dies_recursion" not in _keys("Reanimate")


# ADR-0038 W3 batch 2 unit 3 — the dies_recursion AddKeyword{Persist/
# Undying} arm (CR 702.93a/702.79a): the keyword ITSELF is the dies-return
# ability, so granting it — to self (activated/conditional-static), another
# creature (an ETB/spell grant), or a typed filter (a team-wide "other
# creatures have undying" lord) — is dies-recursion tech regardless of the
# grant's own trigger/static/activated shape or nesting depth (Haunted
# One's grant nests TWICE: GrantStaticAbility -> GrantTrigger -> pump
# sub-ability's AddKeyword).
@pytest.mark.parametrize(
    "name",
    [
        "Antler Skulkin",  # activated, grants to a TARGET creature
        "Cauldron Haze",  # spell, grants to any number of targets
        "Cauldron of Souls",  # activated, grants to any number of targets
        "Dusk Legion Sergeant",  # activated, grants to a typed filter
        "Endling",  # activated, self-grant
        "Isilu, Carrier of Twilight",  # static, typed-filter grant
        "Mikaeus, the Unhallowed",  # static, "other creatures … have undying"
        "Rattleblaze Scarecrow",  # conditional static self-grant
        "Rhys, the Evermore",  # ETB trigger, grants to a target
        "Undying Evil",  # instant, grants to a target
        "Wingrattle Scarecrow",  # conditional static self-grant
        "Haunted One",  # doubly-nested commander grant
    ],
)
def test_dies_recursion_add_keyword_grant_arm(name):
    assert ("dies_recursion", "you", "") in _idents(name)


# ADR-0038 W3 batch 2 unit 3 — the dies_recursion Aura/Equipment AttachedTo
# watcher arm: "When enchanted/equipped creature dies, return it/this card
# to the battlefield" widens the trigger's own watcher from a bare
# ``SelfRef`` to an Aura's ``AttachedTo`` (CR 303.4c) — the Aura/Equipment
# GRANTS the attached creature (or itself) dies-recursion, so the
# Aura/Equipment card is the dies_recursion member.
@pytest.mark.parametrize(
    "name",
    [
        "Changing Loyalty",  # returns the enchanted CREATURE
        "Fungal Fortitude",  # returns the enchanted CREATURE, tapped
        "Journey to Eternity",  # returns the creature, then flips itself
        "Abduction",  # returns the enchanted creature (control-theft Aura)
        "False Demise",  # returns the ENCHANTED CARD (Aura self-return)
        "Fool's Demise",  # returns the ENCHANTED CARD
        "Ghoulish Impetus",  # returns the ENCHANTED CARD
        "Gift of Immortality",  # returns the ENCHANTED CARD
        "Infectious Rage",  # returns the ENCHANTED CARD
        "Kaya's Ghostform",  # dies OR exile, returns the ENCHANTED CARD
        "Minion's Return",  # returns the ENCHANTED CARD
        "Necrogen Communion",  # returns the ENCHANTED CARD
        "Necrotic Plague",  # returns the ENCHANTED CARD to a new host
        "Next of Kin",  # returns the ENCHANTED CARD
        "Oathkeeper, Takeno's Daisho",  # Equipment: equipped creature dies
        "Radiant Grace",  # returns the ENCHANTED CARD, flips itself
        "Reins of the Vinesteed",  # returns the ENCHANTED CARD
        "Resurrection Orb",  # Equipment: equipped creature dies
        "Screams from Within",  # returns the ENCHANTED CARD
        "Shade's Form",  # returns the ENCHANTED CARD
        "Skin Invasion",  # returns the ENCHANTED CARD, flips itself
        "Takklemaggot",  # returns the ENCHANTED CARD to a new host
        "Unhallowed Pact",  # returns the ENCHANTED CARD
        "Unholy Indenture",  # returns the ENCHANTED CARD with a counter
    ],
)
def test_dies_recursion_aura_equipment_attached_to_arm(name):
    assert ("dies_recursion", "you", "") in _idents(name)


# ADR-0038 W3 batch 2 unit 3 — the dies_recursion own-dies self-return arm
# (a creature's OWN dies trigger, no keyword — the SAME "return it to the
# battlefield" shape Young Wolf's undying expands to, just spelled out in
# full oracle text instead of a keyword): a plain conditional return
# (Old-Growth Troll, Reborn Hero, Wave of Rats, Tenacious Dead, Retched
# Wretch, Unstoppable Slasher, Infernal Vessel, Princess Yue), a Phoenix-
# style modal branch (Bogardan Phoenix, Lamplight Phoenix), a
# same-type-share condition (Fang Roku's Companion, Otherworldly Escort),
# a self-transforming Aura-Land loop (Harold and Bob; Earth Village
# Ruffians' earthbend sets the same return up on a land — the lane's
# delayed grant arm, ``_sets_up_dies_return``), an exile-then-reattach (Lucius the
# Eternal), and a delayed-trigger return AT THE BEGINNING OF THE NEXT END
# STEP (Loyal Cathar — a flat ``ParentTarget`` with NO producer effect
# preceding it, so it binds to the trigger's own source); a player-chosen
# attach point that still returns under YOUR OWN control (Accursed
# Witch's "attached to target opponent", ``enters_under: You`` — also a
# no-producer flat ``ParentTarget``) stays included — only an
# ambiguous/opponent-owned return excludes (the sibling hot-potato test
# below).
@pytest.mark.parametrize(
    "name",
    [
        "Old-Growth Troll",
        "Reborn Hero",
        "Wave of Rats",
        "Tenacious Dead",
        "Retched Wretch",
        "Unstoppable Slasher",
        "Infernal Vessel",
        "Princess Yue",
        "Bogardan Phoenix",
        "Lamplight Phoenix",
        "Fang, Roku's Companion",
        "Otherworldly Escort",
        "Harold and Bob, First Numens",
        "Earth Village Ruffians",
        "Lucius the Eternal",
        "Loyal Cathar",
        "Accursed Witch",
        "Nine-Lives Familiar",
    ],
)
def test_dies_recursion_own_dies_self_return_arm(name):
    assert ("dies_recursion", "you", "") in _idents(name)


@pytest.mark.parametrize("name", ["Matter Reshaper", "Clone Shell", "Summoner's Egg"])
def test_dies_recursion_excludes_dies_value_of_another_card(name):
    """The lane's contract is CR 702.93a/702.79a's "return IT to the
    battlefield" — the SAME object that died (CR 603.6c's
    leaves-the-battlefield reference). A dies trigger that puts a
    DIFFERENT card onto the battlefield is dies-VALUE, not recursion:
    Matter Reshaper's revealed top card (phase back-refs it
    ``ParentTarget`` AFTER a ``RevealTop`` producer — the produced card,
    not the dying self) and Clone Shell / Summoner's Egg's face-down
    imprinted card (``TriggeringSource`` next to a ``TurnFaceUp``
    producer). Adjudication override of the W3-batch-2 unit-3 widening,
    which pinned these three as members — conflating two inherently
    different properties (a repeatable death-loop body vs one-shot
    cheat-into-play advantage)."""
    assert "dies_recursion" not in _keys(name)


# ADR-0038 W3 batch 2 unit 3 — the "Enduring" cycle (Bloomburrow):
# "Enchantment Creature — <Animal> Glimmer" bodies whose dies trigger
# returns as a NON-creature enchantment. Own-dies self-return, listed
# separately only because the whole cycle shares one design (CR 700.4).
@pytest.mark.parametrize(
    "name",
    [
        "Enduring Courage",
        "Enduring Curiosity",
        "Enduring Innocence",
        "Enduring Tenacity",
        "Enduring Vitality",
    ],
)
def test_dies_recursion_enduring_cycle(name):
    assert ("dies_recursion", "you", "") in _idents(name)


def test_dies_recursion_replacement_then_delayed_return():
    """Darigaaz Reincarnated's "If ~ would die, instead exile it with three
    egg counters on it" (a REPLACEMENT redirect, CR 614.1 — not a dies
    TRIGGER) + a separate later counter-driven upkeep trigger that
    eventually returns it to the battlefield is a phoenix analog of CR
    702.93a/79a's self-return, read via the DEDICATED replacement+delayed-
    return arm (:func:`_has_exile_then_return_replacement`)."""
    assert ("dies_recursion", "you", "") in _idents("Darigaaz Reincarnated")


def test_dies_recursion_excludes_hot_potato_return():
    """Endless Whispers's "choose target opponent. That player puts this
    card … onto the battlefield UNDER THEIR CONTROL" hands the returned
    object to the CHOSEN opponent (``enters_under`` unset, not "You") — a
    hot-potato give-away, not personal recursion value; legacy never fires
    dies_recursion here either. The discriminator: a player-chosen dies
    trigger is excluded UNLESS the matched return explicitly says
    ``enters_under: "You"`` (Accursed Witch's sibling test keeps that
    case)."""
    assert "dies_recursion" not in _keys("Endless Whispers")


@pytest.mark.parametrize(
    ("name", "dest"),
    [
        ("Alesha, Who Smiles at Death", "battlefield"),
        ("Reanimate", "battlefield"),
        ("Soul Salvage", "hand"),
    ],
)
def test_creature_recursion_arms(name, dest):
    """creature_recursion fires the GY→battlefield reanimation arm (Alesha,
    Reanimate) and the GY→hand recall arm (Soul Salvage — a
    ``ChangeZone(origin: Graveyard, destination: Hand)`` over a Creature
    filter since the v0.23.0 recall migration, task #84), the destination as
    its subject (Phase B 2026-10-20). CR 700.4 / 404."""
    assert ("creature_recursion", "you", dest) in _idents(name)


def test_creature_recursion_needs_creature_core_and_gy_zone():
    """Regrowth's "target card" has no Creature core → no fire (never
    guess); a battlefield bounce (Boomerang) has no graveyard zone → tempo,
    not recursion."""
    assert "creature_recursion" not in _keys("Regrowth")
    assert "creature_recursion" not in _keys("Boomerang")


@pytest.mark.parametrize("name", ["Animate Dead", "Dance of the Dead"])
def test_creature_recursion_attached_to_enchant_cross_ref(name):
    """task #87: the reanimation-Aura's own ChangeZone targets
    ``AttachedTo()`` with NO type filter of its own (CR 303.4f — the
    enchanted permanent, whatever it is). The Creature constraint lives
    solely on the card's OWN printed ``Enchant`` keyword ("enchant
    creature card in a graveyard"). ``_creature_recursion`` cross-
    references that keyword filter (``ConceptTree.card_enchant_core_
    types``) instead of stopping at the empty ``AttachedTo`` filter."""
    assert ("creature_recursion", "you", "battlefield") in _idents(name)


def test_creature_recursion_necromancy_structural():
    """Necromancy's reanimation clause was an upstream parse gap through
    phase v0.23.0 (the whole "become an Aura... put target creature card...
    onto the battlefield" body was one ``GrantAbility.definition`` carrying
    an ``Unimplemented("enchant")`` payload — no ``ChangeZone`` node at
    all, so the lane correctly contributed no signal and never bridged).
    phase v0.25.0 (#640) landed the real ``ChangeZone
    Graveyard→Battlefield`` trigger node — the same structural read Animate
    Dead / Dance of the Dead already ride now serves it."""
    assert ("creature_recursion", "you", "battlefield") in _idents("Necromancy")


@pytest.mark.parametrize(
    ("name", "scope"),
    [
        ("Divination", "you"),  # Draw Fixed 2 — the bulk arm
        ("Phyrexian Arena", "you"),  # Phase Upkeep + Draw Controller
        ("Howling Mine", "each"),  # Phase Draw + ScopedPlayer recipient
        ("Alhammarret's Archive", "you"),  # Draw-replacement (event=Draw)
        # A repeating trigger's single draw (CR 603.2: it fires each time):
        ("Rhystic Study", "you"),  # watches an opponent's cast
        ("Kindred Discovery", "you"),  # watches other creatures enter/attack
        ("Mentor of the Meek", "you"),  # watches another creature enter
        ("Werewolf Pack Leader", "you"),  # watches itself attack, again and again
    ],
)
def test_card_draw_engine_structural_arms(name, scope):
    """card_draw_engine reads the typed amount, the Phase-mode trigger unit
    (the anchor and the Draw SHARE a unit — granularity a, the read the
    stale live-mirror justification said phase couldn't carry), and the
    Draw-replacement doubler (CR 121.1/121.2)."""
    assert ("card_draw_engine", scope, "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        "Opt",
        "Elvish Visionary",
        "Wall of Omens",  # its own entering, once (CR 603.6a)
        "Ichor Wellspring",  # its own dying, once (CR 603.6c)
        "Bounty Board",  # the opponents draw
        "Edric, Spymaster of Trest",  # the damaging creature's controller draws
    ],
)
def test_card_draw_engine_excludes_cantrips(name):
    """A bare cantrip (Opt — count 1) and a one-shot ETB draw (Elvish
    Visionary — the live mirror's ETB skip) are not engines; nor is a trigger
    on the card's own one-time zone change, nor a draw another player makes."""
    assert "card_draw_engine" not in _keys(name)


def test_group_hug_draw_player_scope_all():
    """Temple Bell's Draw rides a ``player_scope: All`` wrapper ("each
    player draws a card" — CR 121.1) → group_hug_draw each."""
    assert ("group_hug_draw", "each", "") in _idents("Temple Bell")


def test_group_hug_draw_excludes_controller_draw():
    """Divination draws for YOU only — no group gift."""
    assert "group_hug_draw" not in _keys("Divination")


def test_group_hug_draw_excludes_scoped_player_each_draw():
    """Howling Mine's each-player Phase-trigger Draw carries the
    ``ScopedPlayer`` recipient — that's card_draw_engine's each-arm
    (CR 121.1), NOT the group-hug gift; ``ScopedPlayer`` is deliberately
    absent from ``_EACH_DRAW_RECIPIENTS``."""
    assert "group_hug_draw" not in _keys("Howling Mine")


def test_group_hug_draw_dropped_subject_synthesis():
    """Stage-A recovery (ADR-0037/0038): Grothama, All-Devouring's
    leaves-the-battlefield trigger ("each player draws cards equal to the
    damage dealt to ~ this turn by sources they control") lands in phase as
    an Unimplemented effect whose own raw text is just the damage-count
    clause — the "each player" SUBJECT is consumed by phase's own parse and
    survives only in the whole-card oracle, so re-decoration (which reads
    the clause's own text) can't reach it.
    ``tree_synthesis._arm_group_hug_draw`` fills the gap from
    ``tree.oracle`` instead, emitting the REAL "draw" concept with
    ``scope="each"`` (ADR-0037/0038, no ``synth_*`` marker), read by the
    lane's synthesized-node branch."""
    assert ("group_hug_draw", "each", "") in _idents("Grothama, All-Devouring")


def test_target_player_draws_directed():
    """Bloodgift Demon's Draw carries the typed ``Player`` recipient (a
    directed/forced draw, CR 121.1) → target_player_draws any."""
    assert ("target_player_draws", "any", "") in _idents("Bloodgift Demon")


def test_target_player_draws_excludes_self_loot_and_group():
    """Careful Study's draw is ``Controller`` (the v0.8.0 self-loot phantom
    is typed away in v0.9.0 — pinned regardless); Temple Bell's each-player
    draw is the group lane."""
    assert "target_player_draws" not in _keys("Careful Study")
    assert "target_player_draws" not in _keys("Temple Bell")


def test_target_player_draws_excludes_replacement_tax():
    """Chains of Mephistopheles' replacement rewrites the draw ("… discards
    a card [and draws] instead") — a rules rewrite, not a directed forced
    draw; replacement units are skipped."""
    assert "target_player_draws" not in _keys("Chains of Mephistopheles")


def test_activated_draw_tap_gate():
    """Sensei's Divining Top's ``{T}: draw`` fires activated_draw (CR
    601.2b); Archfiend of Ifnir's cycling (``Composite[Mana, Discard]``, no
    Tap leaf) stays out."""
    assert ("activated_draw", "you", "") in _idents("Sensei's Divining Top")
    assert "activated_draw" not in _keys("Archfiend of Ifnir")


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Preordain", True),  # scry 2, then draw a card — the paradigm case
        ("Opt", True),  # scry 1, draw a card
        ("Divination", False),  # bare draw-2, no rider — card_draw_engine's
        ("Lightning Bolt", False),  # no draw at all
        ("Sign in Blood", False),  # bare draw-2 + life loss cost, no rider
        ("Bargain", False),  # "target OPPONENT draws a card" — a gift
        ("Ancestral Vision", False),  # suspend draw, no rider, not instant/sorcery-cast
        ("Mulldrifter", False),  # a creature ETB, not Instant/Sorcery
    ],
)
def test_cantrip_bounded_rider_draw(name, should_fire):
    """cantrip fires a low-opportunity-cost Instant/Sorcery whose Draw is a
    FIXED single card riding another effect (CR 121.1), and excludes: a bare
    single-draw spell with no rider (Divination's whole point IS the draw,
    Sign in Blood's rider is a COST not an effect); a directed gift whose
    recipient is Opponent (Bargain); and any non-Instant/Sorcery permanent
    (Ancestral Vision's suspend-cast draw and Mulldrifter's creature ETB are
    a different archetype, task #83 lane-gap fix #5)."""
    assert (("cantrip", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Illusion of Choice", True),  # real Draw node, count=Fixed(1)
        ("Chaotic Strike", True),  # real Draw node, count=Fixed(1)
        ("Aleatory", True),  # real Draw node, count=Fixed(1)
        ("Arcane Endeavor", False),  # "Draw cards equal to" a d8 roll
        ("Mob Verdict", False),  # "For each vote you received, draw a card"
    ],
)
def test_cantrip_requires_explicit_fixed_count(name, should_fire):
    """task #87: the ``has_fixed_count`` tightening. Before this fix, an
    ABSENT ``count`` field (an ``Unimplemented``/synthesized "draw" node
    with no count of its own) satisfied the same "1, non-scaling" numbers
    a genuine ``Fixed(1)`` produces (``amount_factor`` defaults to 1,
    ``amount_is_scaling`` defaults to False for a missing field) — a real
    over-fire, not a synonym for "one card". Illusion of Choice / Chaotic
    Strike / Aleatory carry a REAL typed ``Draw`` node with an explicit
    ``count=Fixed(1)`` and correctly keep firing.

    Arcane Endeavor's "Roll two d8 and choose one result. Draw cards equal
    to that result..." parks the whole draw clause as an Unimplemented
    residue (``recovery.py``'s "draw" ALLOWLIST row) with NO count field
    at all — the flagship over-fire this task closes.

    Mob Verdict's "For each vote you received, draw a card" is the SAME
    Unimplemented-recovered shape (``recovery.py``'s own "draw" row
    comment already group-names it alongside Arcane Endeavor as the
    identical "amount-computed or per-thing draws" residue class) — CR
    701.38d: a vote effect gives each player exactly ONE vote, but
    multiple players can vote for the SAME target, so "votes received" is
    a genuine 0..N-1 board-count in an N-player game, not a bounded 1.
    This correctly drops too, even though it is NOT the card most people
    would name first when picturing this over-fire class."""
    assert (("cantrip", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    "name",
    [
        "Forget",  # "draws as many cards as they discarded this way"
        "Eventide's Shadow",  # "draw cards ... equal to the number of counters"
        "Skyshroud Ambush",  # combat-conditional single draw, no typed Draw node
        "Skull Raid",  # "draw cards equal to the difference"
        "Turtles in Time",  # group-hug SEVEN-card wheel, synthesized draw marker
        "The Wedding of River Song",  # ellipsis-repeat "opponent does the same"
        "Hymn to the Ages",  # "equal to this spell's intensity"
    ],
)
def test_cantrip_corpus_reswept_over_fires(name):
    """task #87 full commander-legal corpus re-diff after the
    ``has_fixed_count`` tightening: 9 total losses, all adjudicated
    genuine (2 pinned above, the other 7 here) — 0 gains. Turtles in
    Time's real Draw node is already ``Fixed(7)`` (never satisfied the
    OLD gate on its own); the over-fire rode a SEPARATE ``tree_synthesis.
    _arm_group_hug_draw`` node (scope="each", no count field of its own,
    synthesized for the "each player who does draws seven cards" idiom)
    that satisfied the same missing-count-as-Fixed(1) numbers. The
    Wedding of River Song's over-fire rode its OWN separate
    ``ellipsis_repeat``-recovered "draw" node (the SAME-unit sibling
    Draw is a real ``Fixed(2)``, but the ellipsis node itself carries no
    count of its own — recovery.py's own docstring: the direction/kind
    comes from the sibling, never a count)."""
    assert "cantrip" not in _keys(name)


@pytest.mark.parametrize("name", ["Preordain", "Sensei's Divining Top"])
def test_topdeck_selection_fires(name):
    """topdeck_selection fires the first-class Scry doer (Preordain) and the
    controller-owned Dig-to-library (SDT). CR 701.22 / 401.1."""
    assert ("topdeck_selection", "you", "") in _idents(name)


def test_topdeck_selection_excludes_opponent_peek():
    """Orcish Spy digs an OPPONENT's library (``player: Player``) — the
    library OWNER is the boundary (checklist #5)."""
    assert "topdeck_selection" not in _keys("Orcish Spy")


def test_topdeck_selection_excludes_search_reveal():
    """Auditore Ambush's "searches their library … reveals it" found-card
    reveal is phase-mislabeled ``RevealTop(player=Controller)`` inside the
    SAME unit as the ``SearchLibrary`` (phase_parse_bug — a found-card
    reveal is not a top-of-library reveal, CR 701.23). The co-residence
    veto keeps the tutor-reveal out; the standalone RevealTop doer still
    fires (rules-lawyer-adjudicated, batch 9)."""
    assert "topdeck_selection" not in _keys("Auditore Ambush")


# ADR-0038 W4 giant (topdeck_selection promotion): five widened/new arms +
# the raw-bleed bucket-B idiom, each pinned against a fixture-built tree.
# CR citations verified via rules-lookup this session (701.13a exile /
# 701.17 mill / 701.20a reveal / 701.22a scry / 701.25a surveil / 401.1
# library-zone ownership / 401.5 look-at-top statics).


def test_topdeck_selection_exile_top_impulse():
    """Urza, Lord High Artificer's "exile the top card" impulse-draw activation
    is an ``ExileTop(player=Controller)`` doer (CR 701.13a) — a shape the
    deleted SWEEP regex's "look at"/"reveal" alternatives never covered."""
    assert ("topdeck_selection", "you", "") in _idents("Urza, Lord High Artificer")


def test_topdeck_selection_reveal_until_dig():
    """Hermit Druid's "reveal cards from the top of your library until you
    reveal a nonland card" is a ``RevealUntil`` dig-until (CR 701.20a) whose
    digger (:func:`reveal_until_player`) resolves "you"."""
    assert ("topdeck_selection", "you", "") in _idents("Hermit Druid")


def test_topdeck_selection_may_look_at_top_static():
    """Bolas's Citadel's "You may look at the top card of your library any
    time" is a ``MayLookAtTopOfLibrary`` static mode (CR 401.5) — the
    deleted SWEEP regex's "top N cards" grammar can't express a bare "top
    card" with no count word, so this whole class was legacy-uncovered."""
    assert ("topdeck_selection", "you", "") in _idents("Bolas's Citadel")


def test_topdeck_selection_mill_then_battlefield():
    """Eivor, Wolf-Kissed's "mill that many cards. You may put a ... card
    from among them onto the battlefield" is a Mill + ChangeZone(Battlefield,
    TrackedSetFiltered) back-reference (CR 701.17 mill / 401.1)."""
    assert ("topdeck_selection", "you", "") in _idents("Eivor, Wolf-Kissed")


def test_topdeck_selection_manifest_bucket_b():
    """Whisperwood Elemental's granted "manifest the top card of your
    library" (CR 701.40) has no Scry/Surveil/Dig/RevealTop/ExileTop node at
    all — the bucket-B verb+top-phrase text idiom is the only way in."""
    assert ("topdeck_selection", "you", "") in _idents("Whisperwood Elemental")


def test_topdeck_selection_exile_top_activated_cost_bucket_b():
    """Arc-Slogger's "Exile the top ten cards of your library: ~ deals 2
    damage ..." activation cost folds into a bare ``Unimplemented`` cost
    node (no ExileTop) — the bucket-B text idiom (CR 701.13a) recovers it."""
    assert ("topdeck_selection", "you", "") in _idents("Arc-Slogger")


def test_topdeck_selection_excludes_opponent_library_exile_top():
    """Gonti, Lord of Luxury digs a TARGET OPPONENT's library with
    ``Dig(player=Controller)`` — the node's ``player`` field names who
    PERFORMS the dig, never whose library it is (CR 401.1); the raw-text
    owner veto (:func:`_topdeck_owner_ok`) is load-bearing here."""
    assert "topdeck_selection" not in _keys("Gonti, Lord of Luxury")


@pytest.mark.parametrize(
    "name",
    [
        "Arjun, the Shifting Flame",  # bottom-of-library, not top (legacy bug)
        "Winter, Cynical Opportunist",  # unrelated Delirium clause bleed
        "Ecological Appreciation",  # tutor-and-reveal, no "top" text at all
    ],
)
def test_topdeck_selection_adjudicated_sheds(name):
    """Three genuine legacy ``old_ir_for`` false positives this session's
    corpus re-measure found and deliberately does NOT reproduce (ADR-0038
    W4 giant batch, live_only 440 -> 4, all adjudicated) — none is a real
    top-of-library curation instance."""
    assert "topdeck_selection" not in _keys(name)


@pytest.mark.parametrize("name", ["Brainstorm", "Sensei's Divining Top"])
def test_topdeck_stack_fires(name):
    """topdeck_stack fires the hand-to-top put (Brainstorm — filter
    controller You) and the SelfRef top put (SDT). CR 401.4."""
    assert ("topdeck_stack", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        "Chronostutter",  # NthFromTop — precise-insertion removal
        "Griptide",  # bounce-to-top REMOVAL (controller None)
        "Aethermage's Touch",  # rest-to-Bottom cleanup
    ],
)
def test_topdeck_stack_position_and_owner_gates(name):
    """The position gate (Top only) and the owner gate (You/SelfRef) keep
    tuck-removal and cleanup puts out (CR 401.4)."""
    assert "topdeck_stack" not in _keys(name)


@pytest.mark.parametrize("name", ["Anafenza, the Foremost", "Accorder Paladin"])
def test_combat_trigger_boost_fires(name):
    """A combat-frame trigger + a pump/counter effect in the SAME unit fires
    combat_trigger_boost (CR 508): Anafenza's attack counter; Accorder
    Paladin's Battle-cry expansion (the keyword-payoff recall — checklist
    #3)."""
    assert ("combat_trigger_boost", "you", "") in _idents(name)


def test_combat_trigger_boost_excludes_combat_damage():
    """Skirk Commando's DamageDone trigger is deliberately excluded so
    Renown/self_counter_grow shapes never over-fire."""
    assert "combat_trigger_boost" not in _keys("Skirk Commando")


def test_land_sacrifice_matters_gitrog():
    """The Gitrog Monster's ``ChangesZoneAll`` → Graveyard land watcher
    (§0.2 mass-mode derivation) fires land_sacrifice_matters; the upkeep
    sac OUTLET stays the disjoint land_sacrifice_makers key."""
    assert ("land_sacrifice_matters", "you", "") in _idents("The Gitrog Monster")


def test_land_sacrifice_matters_excludes_landfall():
    """A land-ETB watcher (Lotus Cobra) is the landfall lane, not the
    lands-to-graveyard payoff."""
    assert "land_sacrifice_matters" not in _keys("Lotus Cobra")


def test_exile_matters_watcher():
    """Ketramose's dest-Exile watcher over a non-self subject fires
    exile_matters (CR 406.1)."""
    assert ("exile_matters", "you", "") in _idents("Ketramose, the New Dawn")


def test_exile_matters_count_operand():
    """recall-completion b2 (ADR-0034): a P/T / X scaler that COUNTS cards standing
    in exile (Beacon Bolt — "damage equal to the instant/sorcery cards you own in
    exile and your graveyard") carries a ZoneCardCount over the exile zone in its
    amount → exile_matters. A structural count-operand read distinct from to:exile
    removal / from:exile cast (CR 406.1)."""
    assert ("exile_matters", "you", "") in _idents("Beacon Bolt")


def test_exile_matters_excludes_self_state_and_dig_cast():
    """God-Eternal Bontu's "when this is exiled" is SELF-state (the live
    #24b boundary); Aetherworks Marvel exiles as part of a dig-cast with no
    exile-watcher trigger; Kaya's Ghostform watches its ENCHANTED object
    (``AttachedTo`` — recursion insurance on one object, not
    exile-as-resource)."""
    assert "exile_matters" not in _keys("God-Eternal Bontu")
    assert "exile_matters" not in _keys("Aetherworks Marvel")
    assert "exile_matters" not in _keys("Kaya's Ghostform")


@pytest.mark.parametrize("name", ["Crackling Drake", "Cosmogoyf"])
def test_exile_matters_static_pt_scaler_arm(name):
    """ADR-0038 W3 batch 5: a characteristic-defining P/T-setting static
    ability carries its exile-zone count operand inside ``modifications``,
    not on an ``amount``/``count``/``value`` effect field — STATIC units
    never populate ``unit.effects`` at all, so the existing count-operand arm
    never reaches it. A direct deep scan of the static node's subtree finds
    either shape: Crackling Drake's ``ZoneCardCount{zone: Exile}``
    ("total number of instant and sorcery cards you own in exile and in your
    graveyard") or Cosmogoyf's plain ``ObjectCount`` over an
    ``InZone{zone: Exile}``-filtered card count ("number of cards you own in
    exile"). CR 406.1 / 613.4c."""
    assert ("exile_matters", "you", "") in _idents(name)


def test_exile_matters_exiled_with_source_arm():
    """ADR-0038 W3 batch 5: Gorex's "choose a card at random exiled with
    Gorex" reads directly from the standing exile pile a MAKER put there
    earlier — a ``ChooseFromZone{zone: Exile, filter: ExiledBySource}``. CR
    406.1."""
    assert ("exile_matters", "you", "") in _idents("Gorex, the Tombshell")


def test_exile_matters_excludes_bare_choose_from_zone_pile_staging():
    """ADR-0038 W3 batch 5 shed: phase emits a BARE
    ``ChooseFromZone{zone: Exile, filter: MISSING}`` as an internal staging
    detail for "look at the top N, separate into piles, choose one" effects
    (Steam Augury) — the piles sit in exile as an implementation artifact,
    never named "exile" in the oracle text at all. Corpus census found 71
    such cards; the ``filter: ExiledBySource`` gate (Gorex, above) is the
    load-bearing discriminant that keeps this lane from flooding on them."""
    assert "exile_matters" not in _keys("Steam Augury")


@pytest.mark.parametrize("name", ["Psychomancer", "Laelia, the Blade Reforged"])
def test_exile_matters_trigger_watcher_baseline_population(name):
    """ADR-0038 W3 batch 6: the pre-existing trigger-watcher arm (a
    ``ChangesZone`` destination-Exile trigger over a NON-self subject) was
    already firing correctly on a ~10-card population the legacy regex never
    recognized (cw_only, unpinned since batch 5). Investigated this session
    (per-card CR reading, not dismissed as noise): Psychomancer's "put into a
    graveyard from the battlefield OR is put into exile from the battlefield"
    hybrid dies/exile watcher and Laelia's "one or more cards are put into
    exile from your library and/or your graveyard" both explicitly watch
    cards landing in exile as a build-around resource — CR 406.1. No code
    change was needed; this pins the population so it stops silently
    depending on an un-tested arm."""
    assert ("exile_matters", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        "Altaïr Ibn-La'Ahad",
        "Livio, Oathsworn Sentinel",
    ],
)
def test_exile_matters_counter_gated_persistent_pile_arm(name):
    """ADR-0038 W3 batch 6 — the "exiled with a [named] counter"
    persistent-pile arm: a per-card-unique counter kind (Altaïr's "memory"
    counter, Livio's "aegis" counter) tracks a maker-populated exile pile the
    SAME way Gorex's ``ExiledBySource`` does, but structured as a plain
    ``Typed`` filter carrying BOTH an ``InZone{zone: Exile}`` property AND a
    ``Counters`` property (of ANY non-"time" kind), reached anywhere in the
    unit's subtree — not just a ``ChooseFromZone``. Altaïr's is on a
    ``CopyTokenOf.source_filter``; Livio's is on the SAME ``ChangeZoneAll``
    filter that cheat_into_play excludes it from (Livio is genuinely
    exile_matters even though it's NOT cheat_into_play — a temporary-exile
    removal-and-release still cares about its own tracked exile pile). CR
    406.1."""
    assert ("exile_matters", "you", "") in _idents(name)


def test_exile_matters_excludes_suspend_time_counter_reuse():
    """ADR-0038 W3 batch 6 shed: phase structures Suspend's "target permanent
    or suspended card [with a time counter]" the SAME way the counter-gated
    persistent-pile arm reads (a suspended card IS structurally in exile with
    a time counter, CR 702.62a) even though Timecrafting's oracle text never
    says "exile" at all. Corpus census (2026-07): every commander-legal "time
    counter on a suspended card" hit shares this shape (Shivan Sand-Mage,
    Fury Charm, Timebender, Clockspinning, Rose Tyler, Amy Pond) — the
    suspend-mechanic's own generic counter manipulation, not an
    exile-as-resource build-around. Gated on ``counter_type == 'time'``: the
    ONLY counter kind reused this way in the corpus."""
    assert "exile_matters" not in _keys("Timecrafting")


def test_exile_matters_remove_counter_from_exiled_card_arm():
    """ADR-0038 W3 batch 6: Mari, the Killing Quill's granted ability
    ("remove a hit counter from a card that player owns in exile") is a
    ``RemoveCounter`` whose OWN ``target`` filter carries
    ``InZone{zone: Exile}`` — the counter kind lives on the effect's
    ``counter_type`` field here, not a filter ``Counters`` property, so the
    persistent-pile arm (which reads filter properties) misses it; a direct
    field read closes the gap. Same "time" counter Suspend-reuse exclusion
    applies (verified against the same corpus). CR 406.1."""
    assert ("exile_matters", "you", "") in _idents("Mari, the Killing Quill")


def test_exile_matters_static_exiled_by_source_arm():
    """ADR-0038 W3 batch 6: Lumbering Battlement's "gets +2/+2 for each card
    exiled WITH IT" counts its OWN maker-populated pile via a static
    ``ObjectCount`` filter carrying ``ExiledBySource`` (not ``InZone{Exile}``)
    — the batch 5 static P/T-scaler arm only read the InZone shape; widened
    to also accept the ExiledBySource shape (the SAME predicate Gorex's
    triggered arm already reads). CR 406.1 / 613.4c."""
    assert (
        "exile_matters",
        "you",
        "",
    ) in _idents("Lumbering Battlement")


@pytest.mark.parametrize(
    "name",
    [
        "Ruin Processor",
        "Oblivion Sower",
        "Rootcoil Creeper",
    ],
)
def test_exile_matters_general_target_arm_change_zone(name):
    """ADR-0038 W5 tails: ANY effect (any origin) whose OWN
    ``target``/``filter`` field is a fresh ``Typed`` selection filter
    carrying ``InZone{zone: Exile}`` references a card STANDING in exile as
    a resource, regardless of what the effect then DOES with it — Ruin
    Processor's trigger sends it to a graveyard ("put a card an opponent
    owns from exile into that player's graveyard"), Oblivion Sower's trigger
    puts it onto the battlefield instead, Rootcoil Creeper's activated
    ability returns it to hand. All three are a ``ChangeZone`` whose
    ``target`` is the Typed+InZone shape — distinct from the
    ``ParentTarget``/``TrackedSet`` blink tell (Flickerwisp / Ephemerate /
    Banisher Priest track ONE already-known object, never re-select via a
    fresh filter). CR 406.1."""
    assert ("exile_matters", "you", "") in _idents(name)


def test_exile_matters_general_target_arm_cast_from_zone():
    """ADR-0038 W5 tails: Tasha, the Witch Queen's -3 ("cast a spell from
    among cards in exile with page counters on them") is a ``CastFromZone``
    whose ``target`` is the SAME Typed+InZone{Exile} shape the ChangeZone
    arm reads — a persistent-pile cast engine, not a one-shot Suspend/
    Foretell self-cast (those target ``SelfRef``/``ParentTarget``, never a
    fresh selection filter). CR 406.1."""
    assert ("exile_matters", "you", "") in _idents("Tasha, the Witch Queen")


def test_exile_matters_general_target_arm_modal_bounce_and_bury():
    """ADR-0038 W5 tails: Sentinel of Lost Lore's ETB is modal — mode 1
    (``Bounce``) returns a card you own in exile with an Adventure to hand;
    mode 2 (``PutAtLibraryPosition``) buries an opponent's exiled Adventure
    card. Both targets are the same Typed+InZone{Exile} shape; the third
    mode (graveyard exile) is unrelated. CR 406.1."""
    assert ("exile_matters", "you", "") in _idents("Sentinel of Lost Lore")


def test_exile_matters_general_target_arm_aggregate():
    """ADR-0038 W5 tails: Ulamog, the Defiler's ETB replacement ("enters with
    a number of +1/+1 counters on it equal to the greatest mana value among
    cards in exile") is a ``PutCounter`` whose count is an ``Aggregate`` qty
    with its OWN ``filter`` carrying InZone{Exile} — a third count-operand
    shape (alongside ZoneCardCount / ObjectCount) the general target/filter
    scan reaches for free since ``Aggregate.filter`` is also a
    ``filter``-named field (Ashiok, Wicked Manipulator's -7 shares the exact
    same shape — CR 406.1 / 613.4c)."""
    assert ("exile_matters", "you", "") in _idents("Ulamog, the Defiler")


def test_exile_matters_general_target_arm_excludes_suspend_reuse_widened():
    """ADR-0038 W5 tails regression guard: Rose Tyler's "put a time counter
    on it for each suspended card you own" sums an ``ObjectCount`` whose
    filter carries BOTH ``InZone{Exile}`` and ``Counters: time`` — the
    identical Suspend-mechanic-reuse shape
    ``test_exile_matters_excludes_suspend_time_counter_reuse`` already
    excludes via the counter-gated-pile arm. The broader general
    target/filter scan and the widened ZoneCardCount/ObjectCount deep scan
    (below) MUST apply the SAME "time" gate or they silently re-admit her
    (caught + fixed this session: an early draft of the widened deep scan
    omitted the gate). CR 406.1 / 702.62a."""
    assert "exile_matters" not in _keys("Rose Tyler")


@pytest.mark.parametrize(
    "name",
    [
        "Crypt Incursion",
        "March of Otherworldly Light",
    ],
)
def test_exile_matters_filtered_tracked_set_size_exiled(name):
    """ADR-0038 W5 tails: a ``FilteredTrackedSetSize`` qty whose
    ``caused_by`` field is ``'Exiled'`` counts the cards an EARLIER effect
    in the SAME resolution chain just exiled — Crypt Incursion's "gain 3
    life for each card exiled this way", March of Otherworldly Light's
    "costs {2} less to cast for each card exiled this way". ``caused_by``
    also carries Destroyed/Sacrificed/Discarded/Milled for OTHER
    zone-change payoffs (2026-07 census); gated narrowly to ``'Exiled'``.
    supplement.py's deleted regex intentionally kept this whole population
    as real exile_matters members. CR 406.1."""
    assert ("exile_matters", "you", "") in _idents(name)


def test_exile_matters_exiled_from_hand_this_resolution():
    """ADR-0038 W5 tails: the "hate a card name" cycle (The Stone Brain /
    Unmoored Ego / Lost Legacy / Necromentia / Deadly Cover-Up / The End /
    Test of Talents) pays its victim off with a bare
    ``ExiledFromHandThisResolution`` qty node — no fields at all. 2026-07
    corpus census: exactly these 7 commander-legal cards, zero false
    positives. CR 406.1."""
    assert ("exile_matters", "you", "") in _idents("The Stone Brain")


def test_exile_matters_search_outside_game_face_up_exile():
    """ADR-0038 W5 tails: Karn, the Great Creator's -2 ("reveal an artifact
    card you own from outside the game or choose a face-up artifact card
    you own in exile") is a ``SearchOutsideGame`` whose ``source_pool`` is
    ``SideboardAndFaceUpExile`` — the ONLY ``source_pool`` variant the
    substrate carries, so tagging it is zero-guess. CR 406.1."""
    assert ("exile_matters", "you", "") in _idents("Karn, the Great Creator")


def test_exile_matters_static_affected_cast_from_exile_keyword_grant():
    """ADR-0038 W5 tails: Wild-Magic Sorcerer's "The first spell you cast
    from exile each turn has cascade" is a STATIC ability whose OWN
    ``affected`` scope is a Typed filter carrying InZone{Exile} — a keyword
    grant restricted to spells cast FROM the exile zone (a build-around
    that wants an ongoing exile pile to cast from). 2026-07 census: exactly
    4 commander-legal cards (also Party Thrasher / Hoarding Broodlord /
    Rassilon, the War President). CR 406.1 / 613.4c."""
    assert ("exile_matters", "you", "") in _idents("Wild-Magic Sorcerer")


@pytest.mark.parametrize(
    "name",
    [
        "Howling Galefang",
        "Dreadlight Monstrosity",
    ],
)
def test_exile_matters_gap_marker_text_fallback(name):
    """ADR-0038 W5 tails: gap-marker text fallback, narrowly scoped (the
    SAME precedent ``plus_one_matters`` established for Pipsqueak / Skarrgan
    Hellkite, CR 602.5). Howling Galefang's "has haste as long as you own a
    card in exile that has an Adventure" decorates as
    ``Unrecognized(text=…)`` (a raw parse residue); Dreadlight Monstrosity's
    "Activate only if you own a card in exile" decorates as an EMPTY
    ``RequiresCondition`` (``data.inner is None``) with no text of its own,
    so the fallback reads the SAME unit's own ``description`` field
    instead. A 2026-07 corpus census of "owns? a card in exile" across
    every commander-legal card found exactly these two (plus Warden of the
    Beyond), zero false positives. CR 406.1."""
    assert ("exile_matters", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        "Serpentine Curve",
        "Niko Defies Destiny",
    ],
)
def test_exile_matters_widened_deep_scan_wrapped_count(name):
    """ADR-0038 W5 tails: a Token/PutCounter-style effect's OWN scaling
    count can nest a ZoneCardCount/ObjectCount UNDER a wrapper field
    (Serpentine Curve's "put X +1/+1 counters on it, where X is … cards you
    own in exile" nests a ``ZoneCardCount`` under ``enter_with_counters``,
    which the amount/count/value-scoped count-operand arm never reaches) or
    inside a scaling operator (Niko Defies Destiny's "gain 2 life for each
    foretold card you own in exile" nests an ``ObjectCount`` under
    ``Multiply`` instead of sitting bare on ``amount``). A full per-effect
    subtree scan (mirroring the STATIC arm's own deep scan) reaches both
    shapes regardless of nesting depth or field name. CR 406.1."""
    assert ("exile_matters", "you", "") in _idents(name)


def test_exile_matters_suspend_reuse_gate_is_structural():
    """ADR-0039 W7 endgame: the ``RemoveCounter``-from-an-exiled-card arm's
    Suspend-reuse exclusion is now the STRUCTURAL ``HasKeywordKind='Suspend'``
    tell (:func:`_has_suspend_keyword_property`), not the ``counter_type ==
    'time'`` NAME proxy — Alaundo the Seer's own "remove a time counter from
    each other card you own in exile" is a home-brewed counter mechanic with
    NO Suspend keyword property anywhere in its target (a real member, a
    mechanism gain), corpus-verified against every genuine Suspend
    RemoveCounter shape this session (CR 406.1/702.62a)."""
    assert ("exile_matters", "you", "") in _idents("Alaundo the Seer")


def test_exile_matters_order_sensitive_tracked_set_size():
    """ADR-0039 W7 endgame: Rysorian Badger's "exile up to two target
    creature cards ... you gain 1 life for each card exiled this way" is a
    bare ``TrackedSetSize`` qty (no ``caused_by`` filter) chained directly
    AFTER its own exile step (:func:`_exile_then_tracked_set_size`,
    order-sensitive). CR 406.1/601.2c."""
    assert ("exile_matters", "you", "") in _idents("Rysorian Badger")


@pytest.mark.parametrize(
    "name",
    [
        # genuine CR 702.62a Suspend-mechanic reuse (the "time" counter on
        # an exiled suspended card is a generic game-rule action, not an
        # exile-as-resource build-around) — the boundary the RemoveCounter/
        # ObjectCount arms' Suspend-keyword-property gate excludes.
        "Rose Tyler",
        "Amy Pond",
    ],
)
def test_exile_matters_sheds_suspend_reuse(name):
    """ADR-0039 W7 endgame: Rose Tyler / Amy Pond both scale off a genuine
    Suspend-keyword-tagged exile pile (``HasKeywordKind='Suspend'`` on the
    relevant filter/target) — the SAME CR 702.62a reuse boundary Alaundo
    the Seer's structural fix correctly does NOT re-admit. Adjudicated
    sheds (2 cards — the full population, not a sample)."""
    assert "exile_matters" not in _keys(name)


@pytest.mark.parametrize("name", ["Mairsil, the Pretender", "Rex, Cyber-Hound"])
def test_exile_matters_bridge_grant_all_activated_abilities(name):
    """ADR-0039 W7 endgame: PROMOTED via the
    ``exile_grant_all_activated_abilities`` ledgered bridge — "~ has all
    activated abilities of all cards [you own] in exile with <kind>
    counters on them" phase's static parser recognizes but fails to
    structure (``Unimplemented(name='static_structure')``, the SAME
    diagnostic family as Bello's animate line). CR 113.10/406.1."""
    assert ("exile_matters", "you", "") in _idents(name)


def test_exile_matters_grolnok_cast_from_exile_counter_pile():
    """ADR-0039 W7 endgame, graduated off the ledger at phase v0.104.0: "You may
    play lands and cast spells from among cards you own in exile with croak
    counters on them" fails the effect parser
    (``Unimplemented(name='effect_structure')``), and the recovery stage's
    ``cast_from_zone`` read marks the cards in exile that exile_matters
    tests. CR 305.1/601.3/406.1."""
    assert ("exile_matters", "you", "") in _idents("Grolnok, the Omnivore")


# invariant: the base has both signals from the two bridges this slice took out
def test_exile_matters_candlekeep_inspiration_counts_cards_in_exile():
    """ "... where X is the number of cards you own in exile and in your
    graveyard ...": typed by our own parser since 2026-12-24, which retired
    the ``candlekeep_inspiration_exile_gy_pt_setter`` and
    ``team_base_pt_quantity_parse_failure`` bridges, so the record is read as
    production reads it. CR 107.3/613.4c/406.1."""
    idents = _idents_as_typed("Candlekeep Inspiration", lambda _rec: None)
    assert ("exile_matters", "you", "") in idents
    assert ("team_boost_or_grant", "you", "base_pt") in idents


def test_exile_matters_bridge_close_encounter_warped_exile_additional_cost():
    """ADR-0039 W7 endgame: PROMOTED via the
    ``close_encounter_warped_exile_additional_cost`` ledgered bridge — the
    additional-cost clause "choose a creature you control or a warped
    creature card you own in exile" is dropped with ZERO trace (unit.costs
    empty, no Unimplemented residue) — an absence proof. CR 601.2f/406.1."""
    assert ("exile_matters", "you", "") in _idents("Close Encounter")


def test_exile_matters_bridge_kaya_emblem_cast_from_exile_drop():
    """ADR-0039 W7 endgame: PROMOTED via the
    ``kaya_emblem_cast_from_exile_drop`` ledgered bridge — the -7 emblem's
    granted trigger names casting "from your hand, from your graveyard, or
    from among cards you own in exile" in its OWN description, but the
    granted CastFromZone's target filter carries ONLY the hand-zone
    branch. CR 601.3/406.1."""
    assert ("exile_matters", "you", "") in _idents("Kaya the Inexorable")


@pytest.mark.parametrize("name", ["Whirler Virtuoso", "Aetherworks Marvel"])
def test_energy_matters_pay_energy_sink(name):
    """A ``PayEnergy`` cost leaf buying a non-mana effect is the energy SINK
    payoff (CR 107.14)."""
    assert ("energy_matters", "you", "") in _idents(name)


def test_energy_matters_excludes_fixing_land_gainer():
    """Aether Hub's pay-{E} ability buys only MANA (the painland-pattern
    non-ramp gate) — it stays energy_makers, not a sink engine."""
    assert "energy_matters" not in _keys("Aether Hub")
    assert ("energy_makers", "you", "") in _idents("Aether Hub")


def test_counter_move_dedicated_key():
    """Nesting Grounds' ``MoveCounters`` fires the dedicated counter_move
    key (CR 122.1); a placer (Renata) never does."""
    assert ("counter_move", "you", "") in _idents("Nesting Grounds")
    assert "counter_move" not in _keys("Renata, Called to the Hunt")


def test_explore_matters_first_class_mode():
    """Wildgrowth Walker's ``Explored`` trigger mode fires explore_matters
    (CR 701.44) — a structural fidelity gain over the live raw
    discriminator; the DOER (Merfolk Branchwalker) stays explore_makers
    only."""
    assert ("explore_matters", "you", "") in _idents("Wildgrowth Walker")
    assert "explore_matters" not in _keys("Merfolk Branchwalker")
    assert "explore_makers" not in _keys("Wildgrowth Walker")


def test_dice_matters_roll_trigger():
    """Brazen Dwarf's ``RolledDie`` trigger fires dice_matters (CR 706.1);
    the roller (Adorable Kitten — RollDie effect) stays dice_makers."""
    assert ("dice_matters", "you", "") in _idents("Brazen Dwarf")
    assert "dice_matters" not in _keys("Adorable Kitten")


def test_extra_upkeep_and_end_step():
    """AdditionalPhase kind routes the non-combat extra phases (CR 500.8):
    Upkeep (Paradox Haze — scope "you" though the recipient is the
    enchanted TriggeringPlayer, mirroring the live build-around scope) and
    End (Y'shtola Rhul)."""
    assert ("extra_upkeep", "you", "") in _idents("Paradox Haze")
    assert ("extra_end_step", "you", "") in _idents("Y'shtola Rhul")


def test_extra_phase_lanes_disjoint():
    """A combat AdditionalPhase (Aurelia) is extra_combats only; the upkeep/
    end keys never fire it, and Paradox Haze never fires extra_combats."""
    keys = _keys("Aurelia, the Warleader")
    assert "extra_upkeep" not in keys
    assert "extra_end_step" not in keys
    assert "extra_combats" not in _keys("Paradox Haze")


def test_facedown_matters_turn_face_up_effect():
    """Break Open's ``TurnFaceUp`` effect references existing face-down
    permanents (CR 708.1) → facedown_matters; the Manifest/Cloak DOERS
    (Cloudform) stay facedown_makers."""
    assert ("facedown_matters", "you", "") in _idents("Break Open")
    assert "facedown_matters" not in _keys("Cloudform")


# ── ADR-0038 W3 batch 6 (facedown_matters promotion) ───────────────────────
# The batch-5 zones agent proved the legacy population is scope-mismatched:
# a plain morph/manifest/cloak MAKER with no genuine payoff fires the legacy
# ``_matters`` lane purely because its OLD-IR per-face keyword tuple drops
# the keyword for a non-mana morph cost (Gathan Raiders "Morph—Discard a
# card" keywords=() vs Krosan Colossus "Morph {4}{U}" keywords=('Morph',)) —
# an artifact of that projection quirk, not a principled cares-about
# boundary (CR 702.37a: Morph is the cast-as-2/2 ability; the maker never
# references an EXISTING face-down object). live_only re-measured at HEAD:
# every one of the 61 legacy-only cards is either this maker-idiom shed
# (33, negative-pinned below) or a genuine structural gap now closed (28
# recovered) — live_only == exactly the shed set, the promotion gate.
@pytest.mark.parametrize(
    "name",
    [
        "Ixidron",  # mass turn-face-down + face-down-count read (CR 613)
        "Nosy Goblin",  # Destroy target w/ FaceDown property (CR 708.2)
        "Kadena, Slinking Sorcerer",  # ETB draw on a face-down creature
        "Karlov Watchdog",  # static mode CantBeTurnedFaceUp (CR 708.3)
        "Paranormal Analyst",  # trigger_event manifestdread (CR 701.62)
        "Smoke Teller",  # LookAtFaceDown w/ FaceDown property (CR 708.5)
        "Exiled Doomsayer",  # morph-cost tax (CR 702.37a)
    ],
)
def test_facedown_matters_recovered_structural(name):
    """Genuine face-down PAYOFF/reference cards the batch-6 structural arms
    (FaceDown-typed marker deep scan, ``manifestdread``/``turnfaceup``
    trigger events, ``EnchantedIsFaceDown``/``CantBeTurnedFaceUp`` typed
    modes, and the ``turn``-named Unimplemented residue reads)
    recover — none of these fire via the last-resort text fallback."""
    assert ("facedown_matters", "you", "") in _idents(name)


def test_facedown_matters_enchanted_is_facedown_condition():
    """Unable to Scream's static carries a typed ``EnchantedIsFaceDown``
    condition ("as long as enchanted creature is face down, it can't be
    turned face up") — the lock references an EXTERNAL face-down state,
    not its own maker action (CR 708.2)."""
    assert ("facedown_matters", "you", "") in _idents("Unable to Scream")


@pytest.mark.parametrize(
    "name",
    [
        "Gathan Raiders",  # plain Morph maker, non-mana cost (CR 702.37a)
        "Whisperwood Elemental",  # plain Manifest maker (CR 701.62 sibling)
        "Gift of Doom",  # self "as ~ is turned face up" morph rider only
    ],
)
def test_facedown_matters_excludes_plain_maker(name):
    """A plain morph/manifest MAKER with no reference to an EXTERNAL
    face-down object never fires facedown_matters — it belongs to
    facedown_makers only (CR 702.37a / 701.62). The legacy population's
    firing on these was the ``_recover_facedown`` regex catching the
    maker's own reminder text, not a genuine payoff; adjudicated shed."""
    assert "facedown_matters" not in _keys(name)


def test_facedown_matters_excludes_name_collision():
    """Cloak and Dagger, Entwined has NO face-down reference in its oracle
    text at all (deathtouch/lifelink + a hand-reveal ETB) — the legacy
    population's firing here was purely a regex name-collision on its own
    "Cloak" name fragment, not a mechanic reference. Adjudicated shed."""
    assert "facedown_matters" not in _keys("Cloak and Dagger, Entwined")


@pytest.mark.parametrize(
    "name",
    [
        "Primal Whisperer",  # "+2/+2 for each face-down creature" count
        "Cyber Conversion",  # "Turn target creature face down" (CR 708.1)
        "Oblivious Bookworm",  # broad "entered ... face down / turned ...
        # face up this turn" condition, not self-referential
    ],
)
def test_facedown_matters_beyond_legacy_gain(name):
    """Genuine facedown_matters cards the legacy regex never covered (no
    "turn ... face up" phrasing in its allowlist for a "turn X face down"
    removal effect, or a bare count/condition read) — beyond-legacy gains,
    CR-grounded (CR 613 count, 708.1 turn-face-down, 708.2/708.3
    condition)."""
    assert ("facedown_matters", "you", "") in _idents(name)


@pytest.mark.parametrize(
    ("name", "extra_flash"),
    [
        ("Leyline of Anticipation", True),  # CastWithKeyword{Flash} static
        ("Snapcaster Mage", False),  # targeted AddKeyword{Flashback} grant
    ],
)
def test_spell_keyword_grant_arms(name, extra_flash):
    """spell_keyword_grant fires the CastWithKeyword static (Leyline — also
    flash_grant + flash_makers) and the targeted spell-class AddKeyword
    grant (Snapcaster's flashback recursion grant). CR 702.8 / 702.34 /
    601.3e."""
    idents = _idents(name)
    assert ("spell_keyword_grant", "you", "") in idents
    assert (("flash_grant", "you", "") in idents) is extra_flash
    assert (("flash_makers", "you", "") in idents) is extra_flash


def test_spell_keyword_grant_excludes_bearer_and_nongrant():
    """A PRINTED-keyword bearer (Faithless Looting's own Flashback) carries
    no grant node; Anafenza grants nothing — neither fires."""
    assert "spell_keyword_grant" not in _keys("Faithless Looting")
    assert "spell_keyword_grant" not in _keys("Anafenza, the Foremost")


@pytest.mark.parametrize(
    "name", ["Crashing Tide", "Colossal Rattlewurm", "Graveyard Shift"]
)
def test_spell_keyword_grant_excludes_conditional_self_flash(name):
    """A conditional PRINTED self-flash ("~ has flash as long as …") parses
    as ``AddKeyword{Flash}`` with ``affected=SelfRef`` — the card grants
    ITSELF castability (CR 702.8a), not your spells: not a flash engine.
    The SelfRef veto keeps all three lanes out (rules-lawyer-adjudicated,
    batch 9)."""
    keys = _keys(name)
    assert "spell_keyword_grant" not in keys
    assert "flash_grant" not in keys
    assert "flash_makers" not in keys


@pytest.mark.parametrize(
    ("name", "conditional"),
    [
        ("Necromancy", False),
        ("Crashing Tide", True),
        ("Graveyard Shift", True),
        ("Mutual Destruction", True),
        ("Take for a Ride", True),
    ],
)
def test_cast_as_though_it_had_flash_reads_casting_options(name, conditional):
    """phase types a spell's own flash permission at the record level, never
    among its abilities: ``casting_options: [{kind: AsThoughHadFlash,
    condition?}]`` — Necromancy's "You may cast this spell as though it had
    flash" with no condition, Crashing Tide's "This spell has flash as long as
    you control a Merfolk" with one. CR 702.8a: flash lets you cast it any time
    you could cast an instant. ``casts_as_though_flash`` reads it, so the card is
    a flash body of yours and acts at instant speed; it grants your other spells
    nothing (no ``flash_grant``)."""
    from mtg_utils._card_ir.crosswalk import (
        at_instant_speed,
        casts_as_though_flash,
        keyword_bodies,
    )

    tree = _raw_tree(name)
    assert casts_as_though_flash(tree)
    assert (tree.card_flash_options[0] is not None) is conditional
    assert "flash" in keyword_bodies(tree)
    assert at_instant_speed(tree, None)
    assert ("keyword_bodies", "you", "flash") in _idents(name)
    assert "flash_grant" not in _keys(name)


@pytest.mark.parametrize(
    ("name", "ident"),
    [
        ("Darkstar Banisher", ("seek_matters", "opponents", "")),
        ("Cackling Observer", ("seek_matters", "opponents", "")),
        ("Spell Queller", ("free_cast", "opponents", "")),
        ("Unidentified Hovership", ("facedown_makers", "opponents", "")),
    ],
)
def test_the_exiled_cards_owners_consolation_is_not_yours(name, ident):
    """A consolation "When ~ leaves the battlefield, the exiled card's owner
    seeks … / may cast that card without paying its mana cost / manifests
    dread": phase hangs
    ``OwnersOfCardsExiledBySource`` on the wrapper over a Controller-relative
    effect. The owner of the card the source answered does it
    (``crosswalk.effects_by_actor``), so the doer lane reads the opponents'
    scope, never yours."""
    idents = _idents(name)
    key = ident[0]
    assert ident in idents
    assert not any(k == key and s == "you" for k, s, _ in idents)


@pytest.mark.parametrize(
    ("name", "ident"),
    [
        ("Cabaretti Revels", ("seek_matters", "you", "")),
        ("Beseech the Mirror", ("free_cast", "you", "")),
        ("Whisperwood Elemental", ("facedown_makers", "you", "manifest")),
    ],
)
def test_your_own_seek_free_cast_and_manifest_stay_yours(name, ident):
    """The same lanes keep a card's own seek, free cast and manifest."""
    assert ident in _idents(name)


def test_the_answered_creatures_controller_manifests_not_you():
    """Reality Shift: "Exile target creature. Its controller manifests the top
    card of their library." The manifest's player is the exiled creature's
    controller (``ParentTargetController`` after an exile of an unrestricted
    target): the answered player's consolation, as Beast Within's token is
    (``crosswalk.acts_for_answered_target``). The record's ``Manifest`` keyword
    no longer reads it as yours: the typed action is the structural arm's to
    scope."""
    idents = _idents("Reality Shift")
    assert ("facedown_makers", "opponents", "") in idents
    assert not any(k == "facedown_makers" and s == "you" for k, s, _ in idents)


def test_another_players_manifest_dread_fills_their_graveyard_not_yours():
    """Unidentified Hovership's "the exiled card's owner manifests dread": CR
    701.62a puts the other card into that player's graveyard, so it reads no
    ``graveyard_makers|you`` and no ``facedown_matters|you``; your own manifest
    dread (Hauntwoods Shrieker) keeps both."""
    hovership = _idents("Unidentified Hovership")
    assert ("graveyard_makers", "you", "") not in hovership
    assert ("facedown_matters", "you", "") not in hovership
    shrieker = _idents("Hauntwoods Shrieker")
    assert ("graveyard_makers", "you", "") in shrieker
    assert ("facedown_matters", "you", "") in shrieker


def test_a_sorcery_without_a_flash_option_is_not_instant_speed():
    """Raise Dead has no casting options: sorcery timing (CR 307.1)."""
    from mtg_utils._card_ir.crosswalk import at_instant_speed, casts_as_though_flash

    tree = _raw_tree("Raise Dead")
    assert not casts_as_though_flash(tree)
    assert not at_instant_speed(tree, None)


@pytest.mark.parametrize("name", ["Duress", "Addle", "Telepathy"])
def test_hand_disruption_fires(name):
    """hand_disruption fires the opponent-directed RevealHand effect
    (Duress — Typed Opponent; Addle — targeted Player) and the RevealHand
    static reaching opponents' hands (Telepathy). CR 402.3."""
    assert ("hand_disruption", "opponents", "") in _idents(name)


@pytest.mark.parametrize("name", ["Goblin Secret Agent", "Land Grant", "Manabond"])
def test_hand_disruption_excludes_self_reveal(name):
    """A SELF-reveal never fires — the reveal must reach ANOTHER player's
    hand: Goblin Secret Agent's upkeep reveal (``Controller``), Land
    Grant's alt-cost reveal, and Manabond's "reveal your hand" (phase's
    bare ``Any`` CARDS target carries no player evidence — never guess)."""
    assert "hand_disruption" not in _keys(name)


def test_hand_disruption_defending_player_recipient():
    """ADR-0037/0038 W3: ``DefendingPlayer`` (Port Inspector: "look at
    defending player's hand") is opponent-directed BY RULE (CR 506.2 — the
    b11 tap_down precedent), joining the always-fire recipient set."""
    assert ("hand_disruption", "opponents", "") in _idents("Port Inspector")


def test_hand_disruption_chosen_player_backreference():
    """ADR-0037/0038 W3: a ``ChosenPlayer`` recipient backreference
    resolves to whichever player a SIBLING ``Choose{choice_type:
    Opponent}`` in the same unit selected (Anointed Peacekeeper: "look at
    an opponent's hand, then choose any card name" — a CR 614/616
    replacement effect chaining Choose -> RevealHand)."""
    assert ("hand_disruption", "opponents", "") in _idents("Anointed Peacekeeper")


def test_hand_disruption_wrapper_player_scope_fallback():
    """ADR-0037/0038 W3: an ambiguous bare ``Any`` RevealHand recipient
    (indistinguishable from a self-reveal by ITS OWN target field) is
    opponent-directed when the OWNING wrapper's ``player_scope`` is
    symmetric-or-wider (Kamahl's Summons: "each player reveals ... from
    their hand" — player_scope All) or explicitly opponent-scoped (Valki,
    God of Lies: "each opponent reveals their hand" — player_scope
    Opponent, carrying the "for each opponent" edict the RevealHand's OWN
    target never does)."""
    assert ("hand_disruption", "opponents", "") in _idents("Kamahl's Summons")
    assert ("hand_disruption", "opponents", "") in _idents("Valki, God of Lies")


def test_hand_disruption_nested_grant_descent():
    """ADR-0037/0038 W3: a ``RevealHand`` buried inside a GRANTED activated
    ability (Dementia Sliver's tribal static: "All Slivers have '{T}:
    Choose a card name. Target opponent reveals a card at random from
    their hand...'") is never its own top-level unit — reached via
    :func:`iter_typed_nodes`'s generic deep walk over the static's
    ``GrantAbility.definition`` field."""
    assert ("hand_disruption", "opponents", "") in _idents("Dementia Sliver")


def test_hand_disruption_hand_revealed_grammar_recovery():
    """ADR-0037/0038 W3: "have defending player play with their hand
    revealed" (Stromgald Spy) is a genuine Unimplemented residue the
    shared clause grammar's third-person-only "hand revealed" static
    idiom recovers to the native RevealHand static mode's own
    ``reveal_hand`` concept — the lane trusts a recovered node
    unconditionally (``ConceptNode.recovered_by``) since the recovered
    ``.node`` carries no target field of its own to re-check."""
    assert ("hand_disruption", "opponents", "") in _idents("Stromgald Spy")


def test_hand_disruption_imperative_reveal_hand_grammar_recovery():
    """ADR-0038 deferral sweep: Alhammarret's "each opponent reveals their
    hand. You choose the name of a nonland card ..." two-sentence blob is
    a genuine Unimplemented residue with no other structure; the
    imperative third-person "reveal(s) {their} hand" grammar arm (token
    ``reveal_hand``, mirroring the STATIC "hand revealed" idiom's
    third-person-only gate) recovers it (CR 402.3)."""
    assert ("hand_disruption", "opponents", "") in _idents("Alhammarret, High Arbiter")


def test_hand_disruption_target_creature_controller_shape():
    """ADR-0038 deferral sweep: Friendly Fire's "target creature's
    controller reveals a card at random from their hand" binds the reveal
    to the targeted creature's controller only in PROSE — phase structures
    a bare ``RevealHand{Any}`` with no player linkage; the corpus-unique
    TargetOnly{Creature}-first-effect + RevealHand{Any} shape is the
    structural read."""
    assert ("hand_disruption", "opponents", "") in _idents("Friendly Fire")


@pytest.mark.parametrize("name", ["Thoughtcutter Agent", "Psychotic Episode"])
def test_hand_disruption_detriment_directed_text_confirmation(name):
    """ADR-0038 deferral sweep (detriment-directed targeting, Dan
    2026-07-10): phase structures only the OTHER half of the compound
    (Thoughtcutter Agent's ``LoseLife``; Psychotic Episode's
    ``RevealTop``) — the hand-reveal half leaves no node at all. A
    detriment-directed recipient (:func:`detriment_directed_scope` ==
    "opponents"; CR 603.3d's targeting freedom acknowledged, not
    contradicted) COMBINED with the ability's own text confirming the
    specific missing "reveals their hand" fact fires the lane."""
    assert ("hand_disruption", "opponents", "") in _idents(name)


def test_hand_disruption_each_player_symmetric_shed():
    """ADR-0038 deferral sweep: Wild Evocation ("at the beginning of EACH
    PLAYER'S upkeep, that player reveals a card at random ...") is the
    each-player SYMMETRIC class — an adjudicated legacy over-fire SHED.
    "Each player" is never folded into "opponents"; it is the
    detriment-directed principle's own stated boundary (its RevealHand
    target is ``ScopedPlayer``, a per-iteration trigger variable)."""
    assert "hand_disruption" not in _keys("Wild Evocation")


def test_hand_disruption_controller_backreference_recall_gain():
    """ADR-0038 deferral sweep: Lay Bare's "Counter target spell. Look at
    its controller's hand." back-references the countered spell's
    controller — legacy's regex misses the backreference, an adjudicated
    beyond-legacy RECALL GAIN over the same look-at-hand class legacy
    already fires (Peek, Glasses of Urza)."""
    assert ("hand_disruption", "opponents", "") in _idents("Lay Bare")


# ── batch 9: the three adjudicated batch-8 follow-up fixes ────────────────────


def test_cheat_into_play_subtype_only_type_evidence():
    """Fix (a): Academy Researchers' put carries a SUBTYPE-only filter
    (``{Subtype: Aura}``, cores ∅) — a non-land subtype IS type evidence
    (phase's filter is correct and complete), so the cheat fires."""
    assert _cheat_subjects_of("Academy Researchers") == {"Enchantment"}


@pytest.mark.parametrize("name", ["Nature's Lore", "Path to Exile"])
def test_cheat_into_play_land_puts_stay_out(name):
    """The land carve-out survives fix (a): Nature's Lore (core Land +
    Subtype Forest) and Path to Exile (basic-Land compensation fetch) are
    excluded by the cores gate BEFORE the subtype path can run — pinned so
    the subtype path can never resurrect them."""
    assert "cheat_into_play" not in _keys(name)


def test_cheat_into_play_dig_to_battlefield_arm():
    """Fix (b): Aethermage's Touch's ``Dig`` lands a Creature on the
    battlefield (destination gate + non-Land cores) — a put, not a cast (CR
    401.1)."""
    assert _cheat_subjects_of("Aethermage's Touch") == {"Creature"}


def test_cheat_into_play_dig_arm_negatives():
    """The dig arm's gates: Elvish Rejuvenator's land dig stays
    extra_land_drop; Aetherworks Marvel's dig-and-CAST has destination None
    (a cast, not a put)."""
    assert "cheat_into_play" not in _keys("Elvish Rejuvenator")
    assert ("extra_land_drop", "you", "") in _idents("Elvish Rejuvenator")
    assert "cheat_into_play" not in _keys("Aetherworks Marvel")


def test_cheat_into_play_arcum_directed_search_narrowing():
    """Fix (c): Arcum Dagsson's search resolves through the sacrificed
    ARTIFACT's controller (``ParentTargetController`` with NO player-target
    marker in the unit — CR 115.1: you choose the target, so the directed
    player is routinely YOU) — the narrowed veto no longer excludes it."""
    assert _cheat_subjects_of("Arcum Dagsson") == {"Artifact"}


def test_cheat_into_play_settle_stays_out():
    """Settle the Wreckage stays out on BOTH gates: its wipe filter carries
    ``controller: TargetPlayer`` (the player-target marker keeps the
    ParentTargetController veto), AND its search filter is ``Any`` (no type
    evidence — never guess)."""
    assert "cheat_into_play" not in _keys("Settle the Wreckage")


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        ("Polymorph", {"Creature"}),
        ("Jalira, Master Polymorphist", {"Creature"}),
    ],
)
def test_cheat_into_play_reveal_until_arm(name, subjects):
    """ADR-0038 W3 batch 5 fix (d): a ``RevealUntil`` whose
    ``kept_destination`` is Battlefield IS the reveal-until-a-match-then-put
    engine (CR 701.15) — Polymorph destroys a creature then reveals until a
    creature card is found and puts it onto the battlefield; Jalira's
    activated ability does the same with a nonlegendary-creature filter."""
    assert _cheat_subjects_of(name) == subjects


def test_cheat_into_play_change_zone_all_arm():
    """ADR-0038 W3 batch 5 fix (c): Warp World's symmetric "each player
    puts all artifact, creature, and land cards revealed this way onto the
    battlefield" rides ``ChangeZoneAll`` with an UNTRACKED (None) origin and
    its real type filter one level deeper on a ``TrackedSetFiltered``
    target — :func:`_change_zone_all_cores` digs the nested filter the
    direct ``effect_filter`` read misses. CR 400.7."""
    assert _cheat_subjects_of("Warp World") == {"Artifact", "Creature"}


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        ("Call of the Wild", {"Creature"}),
        ("Clone Shell", {"Creature"}),
    ],
)
def test_cheat_into_play_revealed_has_card_type_arm(name, subjects):
    """ADR-0038 W3 batch 5 fix (e): the type check rides a typed
    ``RevealedHasCardType`` CONDITION on the sub-ability, not a filter on the
    ``ChangeZone`` itself — :func:`iter_condition_sites` reaches it.
    Call of the Wild: "Reveal the top card. If it's a creature card, put it
    onto the battlefield." (``ParentTarget``). Clone Shell: the imprint
    cycle's "turn the exiled card face up... put it onto the battlefield"
    (``TriggeringSource``, gated to a unit with a ``turn_face_up`` producer —
    landmine #7i). CR 400.7 / 701.36c."""
    assert _cheat_subjects_of(name) == subjects


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        ("Angel's Herald", {""}),
        ("Llanowar Sentinel", {""}),
    ],
)
def test_cheat_into_play_named_tutor_arm(name, subjects):
    """ADR-0038 W3 batch 5 fix (f): a ``SearchLibrary`` naming a SPECIFIC
    card carries NO type_filters at all (CR 201.4 — a name isn't a type), so
    the sibling-core / sibling-subtype fallbacks both come up empty. Corpus
    census (2026-07): every commander-legal single-tutor, named,
    coreless unit paired with a ``ChangeZone{Battlefield}`` names a
    creature, never a land — a Named property alone is sufficient type
    evidence for this narrow (single-tutor) shape."""
    assert _cheat_subjects_of(name) == subjects


@pytest.mark.parametrize(
    "name",
    ["Living Death", "Faith's Reward", "Verdant Crescendo"],
)
def test_cheat_into_play_excludes_reanimation_and_ambiguous_tutor_pairing(name):
    """ADR-0038 W3 batch 5 sheds — three distinct false-positive risks the
    ChangeZoneAll/named-tutor widenings introduced, each closed by a
    targeted structural gate rather than reverting the widening:

    * Living Death — "Each player exiles all creature cards from their
      graveyard... puts all cards they exiled this way onto the
      battlefield." The classic EDH "reanimator" card: exile is a rules
      workaround for the symmetric wording, not a cheat build-around. An
      EARLIER Graveyard-origin zone change in the same unit excludes it
      (checklist #2; CR 400.7 / 700.4).
    * Faith's Reward — "Return to the battlefield all permanent cards in
      your graveyard that were put there from the battlefield this turn."
      Origin is left untracked (None) but the target filter carries an
      ``InZone: Graveyard`` property directly — excluded on that.
    * Verdant Crescendo — "Search your library for a basic land card and
      put it onto the battlefield tapped. Search your library and graveyard
      for a card named Nissa... reveal it, put it into your hand" — TWO
      tutor calls in one unit; phase mis-tags the SECOND search's
      ChangeZone destination as Battlefield even though the card text puts
      it into hand. :func:`_sibling_named_tutor_no_core` requires EXACTLY
      ONE tutor per unit — an ambiguous multi-tutor pairing never fires.
    """
    assert "cheat_into_play" not in _keys(name)


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        # Artifact alone: phase parks the rest of its "artifact, creature, or
        # land card" check as an Unimplemented residue.
        ("Arbiter of the Ideal", {"Artifact"}),
        ("Hew the Entwood", {""}),
        ("Pyxis of Pandemonium", {""}),
    ],
)
def test_cheat_into_play_batch5_cw_only_baseline_gains(name, subjects):
    """ADR-0038 W3 batch 6 — three cw_only cards flagged "pending closer
    review" at the end of batch 5, investigated this session and confirmed
    LEGIT gains (the existing arms already fire correctly; the legacy regex
    simply never recognized them, so they were never pinned):

    * Arbiter of the Ideal — the batch 5 fix (e) RevealedHasCardType arm
      (Inspired trigger: reveal top, "if it's an artifact, creature, or land
      card, you may put it onto the battlefield" — CR 400.7).
    * Hew the Entwood — the batch 5 fix (c) ChangeZoneAll arm reading the
      nonland-card type filter (``Typed(['Card', Non(Land)])``).
    * Pyxis of Pandemonium — the SAME ChangeZoneAll arm on the symmetric
      "each player turns face up all cards they own exiled with this
      artifact, then puts all permanent cards among them onto the
      battlefield" idiom.
    """
    assert _cheat_subjects_of(name) == subjects


@pytest.mark.parametrize("name", ["Boneyard Parley", "Rejoin the Fight"])
def test_cheat_into_play_excludes_graveyard_intermediate_pile(name):
    """ADR-0038 W3 batch 6 sheds — two more graveyard-sourced reanimation
    shapes the ChangeZoneAll/origin=None arm needed to exclude, both
    "pending closer review" at the end of batch 5:

    * Boneyard Parley — "Exile up to five target creature cards from
      graveyards... Put all cards from the pile of your choice onto the
      battlefield under your control." An EARLIER ``ChangeZone`` leaves
      ``origin=None`` (untracked) but its OWN target filter carries the
      ``InZone: Graveyard`` evidence instead of a tracked origin — the
      sibling scan now reads that filter too (checklist #2; CR 400.1).
    * Rejoin the Fight — "Mill three cards... each opponent chooses a
      creature card in your graveyard... Return each card chosen this way to
      the battlefield under your control." Reanimates via a direct
      ``ChooseFromZone{zone: Graveyard}`` selector, no ``ChangeZone`` at all
      — the sibling scan also excludes on that shape.
    """
    assert "cheat_into_play" not in _keys(name)


def test_cheat_into_play_excludes_counter_gated_removal_release():
    """ADR-0038 W3 batch 6 shed: Livio, Oathsworn Sentinel's "Return all
    exiled cards with aegis counters on them to the battlefield under their
    owners' control" reads the SAME ChangeZoneAll shape as Warp World, but
    its filter carries a ``Counters`` property (an "exiled WITH a counter"
    persistent-pile marker) sourced from a TARGETED battlefield creature
    (its own earlier activated ability exiles "another target creature") and
    explicitly returns it to its OWNER, not the caster — a temporary-exile
    REMOVAL effect (Banisher-Priest class), not a cheat build-around (CR
    610.3c — a returned object defaults to its owner's control absent an
    explicit transfer). A 2026-07 corpus census found Livio is the SOLE
    Counters-bearing filter in the ChangeZoneAll{Battlefield, origin: None}
    population — Warp World / Over the Top / Manabond / Tezzeret, Master of
    the Bridge / Pyxis of Pandemonium all carry EMPTY filter properties, so
    the narrow Counters-presence gate leaves every other gain untouched."""
    assert "cheat_into_play" not in _keys("Livio, Oathsworn Sentinel")


def test_cheat_into_play_target_matches_filter_reveal_arm():
    """ADR-0038 W3 batch 6 widens the fix (e) reveal-then-put condition tag
    accepted: a ``TargetMatchesFilter`` on the SAME reveal-producing chain is
    the SAME "if it's a permanent/creature/land card" check phase sometimes
    structures as a target-match instead of ``RevealedHasCardType`` — Chaos
    Warp: "reveals the top card...If it's a permanent card, they put it onto
    the battlefield." Corpus census: every other commander-legal
    ``TargetMatchesFilter`` hit on a reveal-producing unit is this exact
    idiom (Aid from the Cowl, Skirk Drill Sergeant, N'Yami-Class Mother
    Ship, Bison Whistle). CR 400.7.

    task #91 — scope "any", not "you": "The owner of target permanent
    shuffles it into their library, then reveals..., they put it onto the
    battlefield" benefits the OWNER of the shuffled permanent (usually an
    opponent), not the caster — CR 108.3. The OTHER named cards above keep
    scope "you" (no ParentTargetOwner recipient in their chain)."""
    assert ("cheat_into_play", "any", "") in _idents("Chaos Warp")


def test_cheat_into_play_excludes_dies_recursion_chain_order():
    """ADR-0038 W3 batch 6 shed: the TargetMatchesFilter widening exposed a
    latent looseness in the existing TriggeringSource+turn_face_up carve-out
    (originally written for Clone Shell / Summoner's Egg's imprint cycle,
    which chains ``turn_face_up`` FIRST then the ``change_zone`` put). Yarus,
    Roar of the Old Gods's "Whenever a face-down creature you control DIES,
    return it to the battlefield... if it's a permanent card, then turn it
    face up" chains the ``change_zone`` FIRST — the put's ``TriggeringSource``
    there is the ORIGINAL dies-trigger subject (the just-died creature
    itself, CR 700.4), not a forwarded turn_face_up result — dies_recursion,
    not a cheat (checklist #2). ``unit.effects`` preserves the linear
    sub_ability chain order (verified 2026-07), so requiring the
    turn_face_up's index precede the change_zone's index is a precise,
    zero-guess fix that leaves Clone Shell / Summoner's Egg untouched."""
    assert "cheat_into_play" not in _keys("Yarus, Roar of the Old Gods")


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        ("Finale of Devastation", {"Creature"}),
        ("Boonweaver Giant", {"Enchantment"}),
    ],
)
def test_cheat_into_play_tutor_untracked_origin_arm(name, subjects):
    """ADR-0038 W5 tails gain: a same-unit ``tutor`` (SearchLibrary) sibling
    is STILL search-and-put type evidence when the put's own ``ChangeZone``
    origin is untracked (None) rather than "Library" — phase leaves origin
    untracked for this idiom far more often than tracked (CR 400.7). Finale
    of Devastation's single-zone ``Library``/``Graveyard`` tutor names
    Creature directly; Boonweaver Giant's THREE-zone
    (Graveyard/Hand/Library) Aura tutor stays included too — CR 400.7 makes
    no distinction by source zone, and a 2026-07 corpus census found no
    Graveyard-touching tutor among the 46 same-unit hits searches Graveyard
    ALONE (every one also searches Hand and/or Library), so this widening
    never collides with the pure-graveyard reanimation lane."""
    assert _cheat_subjects_of(name) == subjects


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        ("Zara, Renegade Recruiter", {"Creature"}),
        ("Treacherous Urge", {"Creature"}),
    ],
)
def test_cheat_into_play_reveal_hand_untracked_origin_arm(name, subjects):
    """ADR-0038 W5 tails gain: the SAME untracked-origin widening also
    covers a same-unit ``reveal_hand`` sibling — Zara's "look at defending
    player's hand... put a creature card from it onto the battlefield under
    your control" and Treacherous Urge's "target opponent reveals their
    hand. You may put a creature card from it onto the battlefield under
    your control" (CR 400.7 — the hand is simply another zone the cheat
    reads from, same as the library). A 2026-07 census found only 5
    same-unit tutor/reveal_hand + ``ChangeZone{Battlefield, origin: None}``
    hits total off reveal_hand, all genuine (the 2 lacking type evidence —
    Retraced Image's name-match, Eladamri's ambiguous hand-or-library
    reveal — correctly stay excluded, never guessed)."""
    assert _cheat_subjects_of(name) == subjects


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        ("Armored Skyhunter", {"Artifact", "Enchantment"}),
        ("Gilgamesh, Master-at-Arms", {"Artifact"}),
    ],
)
def test_cheat_into_play_dig_subtype_only_arm(name, subjects):
    """ADR-0038 W5 tails gain: the fix (a) subtype-only type-evidence
    fallback (already given to the ChangeZone arm) now ALSO covers the Dig
    arm — Armored Skyhunter's "look at the top six cards... put an Aura or
    Equipment card from among them onto the battlefield" and Gilgamesh's
    Equipment-only dig carry no CORE type at all (CR 205.3 — a subtype
    isn't a core type), so the core-only read came up empty and never
    guessed until this fallback."""
    assert _cheat_subjects_of(name) == subjects


def test_cheat_into_play_dig_subtype_land_subtype_stays_out():
    """ADR-0038 W5 tails shed guard: Nine-Fingers Keene's "you may put a
    Gate card from among them onto the battlefield" is EXCLUDED by the new
    Dig subtype fallback, not a gap in it — ``Gate`` is itself a LAND
    subtype (CR 205.3i — Gate is a land type), so this is genuine land ramp
    (extra_land_drop), not a cheat build-around; the existing
    ``LAND_SUBTYPES`` gate correctly declines to fire."""
    assert "cheat_into_play" not in _keys("Nine-Fingers Keene")


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        ("Indomitable Creativity", {"Artifact", "Creature"}),
        ("Dubious Challenge", {"Creature"}),
    ],
)
def test_cheat_into_play_exile_origin_tracked_set_arm(name, subjects):
    """ADR-0038 W5 tails gain: a ``ChangeZoneAll{Battlefield, origin: Exile}``
    whose own target is a BARE, untyped ``TrackedSet`` reads its type
    evidence off the SAME unit's earlier LIBRARY-sourced exile-populating
    producer (CR 400.7) — Indomitable Creativity's
    ``RevealUntil{kept_destination: Exile}`` filter directly, Dubious
    Challenge's ``ChangeZone{destination: Exile}`` chained after a ``Dig``
    (the Dig sibling proves the exile step is library-top, not a blink of
    an existing permanent)."""
    assert _cheat_subjects_of(name) == subjects


def test_cheat_into_play_exile_origin_arm_excludes_self_blink():
    """ADR-0038 W5 tails shed guard: Sword of Hearth and Home's "exile
    equipped creature, then return it to the battlefield under its owner's
    control" ALSO carries a ``ChangeZoneAll{Battlefield, origin: Exile,
    target: TrackedSet}`` shape, but its exile step targets an EXISTING
    battlefield permanent (a self-blink, origin untracked, no dig/
    reveal_until sibling proving a library-top pile) — CR 610.3c defaults
    the return to the OWNER's control, and this is retriggering the
    creature's own ETB value, not a cheat build-around. The producer gate
    (origin: Library OR a same-unit dig/reveal_until sibling) correctly
    excludes it."""
    assert "cheat_into_play" not in _keys("Sword of Hearth and Home")


def test_cheat_into_play_mixed_land_tutor_requires_enters_under():
    """ADR-0038 W5 tails shed guard: Archdruid's Charm's "Search your
    library for a creature or land card... Put it onto the battlefield
    tapped if it's a land card. Otherwise, put it into your hand" collapses
    onto ONE unconditional ``ChangeZone`` — phase drops the "otherwise
    hand" branch entirely, so the mixed Or(Creature, Land) tutor filter
    can't be trusted as "this exact set enters the battlefield" (never
    guess). Eternal Dominion's genuine unconditional multi-type
    Bribery-class cheat ("Search target opponent's library for an
    artifact, creature, enchantment, or land card. Put that card onto the
    battlefield under your control.") carries the stronger ``enters_under:
    You`` marker and stays included — the gate requires it only when the
    sibling tutor's core set MIXES Land with a non-Land type."""
    assert "cheat_into_play" not in _keys("Archdruid's Charm")
    assert _cheat_subjects_of("Eternal Dominion") == {
        "Artifact",
        "Creature",
        "Enchantment",
    }


def test_cheat_into_play_mutate_exile_from_top_until_arm():
    """ADR-0038 W5 tails gain: Illuna, Apex of Wishes's "Whenever this
    creature mutates, exile cards from the top of your library until you
    exile a nonland permanent card. Put that card onto the battlefield or
    into your hand" (CR 702.140a — mutate) rides phase's
    ``ExileFromTopUntil`` node (already mapped to the ``reveal_until``
    concept), whose type evidence lives on a ``NextMatches`` condition
    wrapping its ``until`` field — a different SITE than ``RevealUntil``'s
    ``kept_destination``/``filter`` pair the existing fix (d) arm reads."""
    assert _cheat_subjects_of("Illuna, Apex of Wishes") == {""}


def test_cheat_into_play_exile_top_producer_arm():
    """ADR-0038 W5 tails gain: ``exile_top`` joins the fix (e) reveal-
    producer tuple — Primal Surge's "Exile the top card of your library. If
    it's a permanent card, you may put it onto the battlefield" (CR 400.7)
    carries its type check as a ``TargetMatchesFilter{Permanent}``
    condition on the SAME chain, exactly the shape fix (e) already reads
    for ``reveal_top``/``reveal_until``/``dig``/``turn_face_up`` producers —
    ``exile_top`` was simply missing from the producer gate."""
    assert _cheat_subjects_of("Primal Surge") == {""}


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        ("Tezzeret, Artifice Master", {""}),
        ("Garruk, Unleashed", {"Creature"}),
    ],
)
def test_cheat_into_play_nested_emblem_tutor_put_arm(name, subjects):
    """ADR-0038 W5 tails gain: the planeswalker "you get an emblem with 'At
    the beginning of your end step, search your library for a [type] card,
    put it onto the battlefield, then shuffle'" idiom (CR 400.7 / 121.4a —
    an emblem is not a card, so its granted ability is read straight off
    the ``CreateEmblem`` construct) is the SAME search-and-put pair the
    main tutor arm reads, just nested inside the emblem's own granted
    trigger definition (``CreateEmblem.triggers[].execute`` — the linear
    raw ``S_execute``/``S_sub_ability`` phase chain, not a flat
    ``unit.effects`` ConceptNode list), reached via the SAME
    ``iter_nested_trigger_defs`` shared descent every other granted-ability
    lane already uses."""
    assert _cheat_subjects_of(name) == subjects


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        ("From Father to Son", {"Artifact"}),
        ("The Five Doctors", {"Creature"}),
        ("The Hunger Tide Rises", {"Creature"}),
    ],
)
def test_cheat_into_play_w5_conditional_gain_baseline(name, subjects):
    """ADR-0038 W5 tails gain: three MORE cw_only cards surfaced by the
    tutor-widening investigation, confirmed LEGIT gains (existing arms fire
    correctly; legacy's regex simply never recognized the phrasing):

    * From Father to Son — "Search your library for a Vehicle card...put
      it into your hand. If this spell was cast from a graveyard, put that
      card onto the battlefield instead" — a ``ConditionInstead{
      CastFromZone: Graveyard}`` gates the SAME tutor+put pair (CR 400.7
      applies regardless of the triggering condition).
    * The Five Doctors — "...put them into your hand. If this spell was
      kicked, put those cards onto the battlefield instead" — an
      ``AdditionalCostPaid`` (kicker) condition gates it; its Doctor-subtype
      tutor filter carries no core type, needing the subtype fallback too.
    * The Hunger Tide Rises — Saga chapter IV: "Search your library and/or
      graveyard for a creature card...and put it onto the battlefield" —
      unconditional, single Creature core; legacy's regex apparently misses
      the Saga chapter-ability phrasing entirely.
    """
    assert _cheat_subjects_of(name) == subjects


def test_cheat_into_play_nested_grant_trigger_reveal_until_arm():
    """ADR-0038 W5b gain: Shifting Shadow's Aura grants (via ``GrantTrigger``,
    CR 113.6) "At the beginning of your upkeep, destroy this creature.
    Reveal cards from the top of your library until you reveal a creature
    card. Put that card onto the battlefield and attach Shifting Shadow to
    it..." — the SAME ``RevealUntil{kept_destination: Battlefield}`` shape
    fix (d) already reads at the top level (CR 400.7), just nested inside
    the granted trigger's own raw effect chain
    (:func:`iter_nested_trigger_defs`) rather than a flat
    ``unit.effects`` ConceptNode. A 2026-07 corpus census of every
    commander-legal nested-granted-trigger chain found this is the ONLY
    ``RevealUntil{Battlefield}`` hit besides Time Lord Regeneration
    (below); both carry a Creature core."""
    assert _cheat_subjects_of("Shifting Shadow") == {"Creature"}


def test_cheat_into_play_nested_grant_trigger_reveal_until_time_lord():
    """ADR-0038 W5b gain: Time Lord Regeneration's "target Time Lord you
    control gains 'When this creature dies, reveal cards from the top of
    your library until you reveal a Time Lord creature card. Put that card
    onto the battlefield...'" — the granted delayed dies-trigger carries a
    nested ``RevealUntil{kept_destination: Battlefield}`` with a Time Lord
    subtype-and-Creature-core filter, read by the same nested descent as
    Shifting Shadow (CR 400.7)."""
    assert _cheat_subjects_of("Time Lord Regeneration") == {"Creature"}


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        ("Hunting Grounds", {"Creature"}),
        ("Summoner's Grimoire", {"Creature"}),
    ],
)
def test_cheat_into_play_nested_grant_trigger_hand_put_arm(name, subjects):
    """ADR-0038 W5b gain: a nested ``GrantTrigger``'s own ``ChangeZone
    {Battlefield, origin: Hand}`` is the SAME hand-put shape the top-level
    arm already admits (CR 400.7) — Hunting Grounds's Threshold grant
    ("Whenever an opponent casts a spell, you may put a creature card
    from your hand onto the battlefield") and Summoner's Grimoire's
    Equipment grant ("Whenever this creature attacks, you may put a
    creature card from your hand onto the battlefield..."), both read via
    the SAME nested descent as the RevealUntil arm above. Narrowly gated
    to origin ``'Hand'`` — a nested ``'Library'`` origin is already the
    SearchLibrary+ChangeZone tutor pair :func:`_nested_emblem_tutor_put`
    reads (Tezzeret, Artifice Master; Garruk, Unleashed), and a nested
    ``'Graveyard'`` origin is reanimation (checklist #2), never admitted
    here."""
    assert _cheat_subjects_of(name) == subjects


def test_cheat_into_play_nested_grant_trigger_excludes_reanimation():
    """ADR-0038 W5b shed guard: a 2026-07 census of every commander-legal
    nested-``GrantTrigger``/``CreateEmblem`` chain carrying a
    Battlefield-destined ``ChangeZone`` found a large "return this
    creature to the battlefield" self-reanimation class (Feign Death,
    Undying Malice, Rekindling Phoenix, Liliana, Waker of the Dead,
    Archpriest of Shadows, Guardian Scalelord, and more) — every one
    carries EITHER an explicit ``origin: 'Graveyard'`` (excluded by the
    Hand-only origin allow-list) OR an untyped, subject-less
    ``ChangeZone`` with no core/subtype filter at all (a back-reference to
    the just-exiled/died creature, not a type search — excluded by the
    never-guess type-evidence gate). Verified zero false hits: this arm
    never fires for Feign Death."""
    assert "cheat_into_play" not in _keys("Feign Death")


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        ("Call to the Kindred", {"Creature"}),
        ("Lord of the Void", {"Creature"}),
        ("Lonis, Cryptozoologist", {""}),
        ("Anzrag's Rampage", {"Creature"}),
    ],
)
def test_cheat_into_play_untracked_origin_extends_to_dig_reveal_exile_top(
    name, subjects
):
    """ADR-0038 W6 endgame gain: the SAME untracked-origin (``origin: None``)
    trust the tutor/reveal_hand widening already gives (W5 tails) extends to
    a ``dig``/``reveal_top``/``exile_top`` sibling — each of these ALSO
    populates a library/exile-top ``TrackedSet`` the ChangeZone's own
    ``target=TrackedSetFiltered`` names by its OWN core type
    (:func:`_change_zone_all_cores`), never a type borrowed from the
    sibling:

    * Call to the Kindred — a tribal ``Dig`` sibling; the put's own
      ``TrackedSetFiltered`` filter carries ``SharesQuality{CreatureType}``
      + a Creature core.
    * Lord of the Void — an ``ExileTop`` sibling; the put's own
      ``TrackedSetFiltered`` carries a bare Creature core.
    * Lonis, Cryptozoologist — a ``RevealTop`` sibling (an OPPONENT's
      library, control is orthogonal per CR 400.7); the put's own
      ``TrackedSetFiltered`` carries ``Cmc<=X`` + a nonland-Permanent core.
    * Anzrag's Rampage — an ``ExileTop`` sibling; the put's own
      ``TrackedSetFiltered`` carries ``And[Creature, ExiledBySource]``.

    Corpus-verified narrow (2026-07 census of every commander-legal
    ``dig``/``reveal_top``/``exile_top`` + ChangeZone{Battlefield, origin:
    None} pair, 63 hits): the land-only / self-blink shapes this widening
    could otherwise catch stay excluded downstream (see the shed guard
    below). CR 400.7."""
    assert _cheat_subjects_of(name) == subjects


def test_cheat_into_play_untracked_origin_widening_excludes_land_only():
    """ADR-0038 W6 endgame shed guard: the dig/reveal_top/exile_top origin
    widening above does NOT resurrect a land-only put as a cheat. Zimone's
    Experiment's "Put all land cards revealed this way onto the
    battlefield tapped and put all creature cards revealed this way into
    your hand" carries a ``Dig`` sibling (now admitted by the widening)
    feeding a ``ChangeZoneAll{Battlefield, origin: None, target:
    TrackedSetFiltered{filter: Typed(['Land'])}}`` — the SAME
    ``cores <= {"Land"}`` gate every other arm uses still excludes it
    (extra_land_drop's territory, not a cheat; the SEPARATE Hand-destined
    ChangeZoneAll for the creature half is not a battlefield put at all).
    """
    assert "cheat_into_play" not in _keys("Zimone's Experiment")


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        ("Whiskervale Forerunner", {"Creature"}),
        ("Break Out", {"Creature"}),
    ],
)
def test_cheat_into_play_reveal_producer_own_filter_fallback(name, subjects):
    """ADR-0038 W6 endgame gain: when the fix-(e) reveal-producer chain
    carries NO ``RevealedHasCardType``/``TargetMatchesFilter`` condition at
    all — Whiskervale Forerunner's own gate is ``IsYourTurn()`` (a TIMING
    condition, not a type check); Break Out's "if that card has mana value
    2 or less" is swallowed with no residue — the SAME sibling ``Dig``
    that gates entry into the walk already carries real type evidence on
    its OWN filter (Creature core, cmc-limited but that doesn't change the
    core read), read via :func:`_reveal_producer_cores` /
    :func:`_reveal_producer_subtypes` (the dig/reveal_top/exile_top
    counterpart of :func:`_sibling_selector_cores`). Only tried when the
    condition walk found nothing type-shaped, so an explicit land-only
    condition elsewhere is never overridden. CR 400.7."""
    assert _cheat_subjects_of(name) == subjects


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        ("Hei Bai, Forest Guardian", {"Enchantment"}),
        ("Songbirds' Blessing", {"Enchantment"}),
        ("Genesis Storm", {""}),
    ],
)
def test_cheat_into_play_kept_optional_to_battlefield_arm(name, subjects):
    """ADR-0038 W6 endgame gain: fix (d)'s RevealUntil destination read
    widens to ALSO accept phase's typed ``kept_optional_to == "Battlefield"``
    field (alongside the existing ``kept_destination == "Battlefield"``
    check) — the "you may put that card onto the battlefield [otherwise it
    stays with the rest]" OPTIONAL-put idiom, where ``kept_destination``
    itself carries the DEFAULT (non-optional) resting place:

    * Hei Bai, Forest Guardian — ``kept_destination: 'Library'``,
      ``kept_optional_to: 'Battlefield'``, a Shrine-subtype filter.
    * Songbirds' Blessing — ``kept_destination: 'Hand'``,
      ``kept_optional_to: 'Battlefield'``, an Aura-subtype filter.
    * Genesis Storm — ``kept_destination: 'Library'``,
      ``kept_optional_to: 'Battlefield'``, a nonland-Permanent core filter.

    Same never-guess core/subtype type-evidence gate either way (a
    land-only ``kept_optional_to`` filter still never fires). CR 400.7."""
    assert _cheat_subjects_of(name) == subjects


def test_cheat_into_play_named_tutor_or_widening():
    """ADR-0038 W6 endgame gain: fix (f)'s named-tutor-with-no-core check
    (:func:`_sibling_named_tutor_no_core`) generalizes to an ``Or`` of
    named alternatives via :func:`_filter_all_named` — Agency Outfitter's
    "search your graveyard, hand and/or library for a card named
    Magnifying Glass and/or a card named Thinking Cap and put them onto
    the battlefield" carries ``Or[Typed(Named='magnifying glass'),
    Typed(Named='thinking cap')]``, neither branch carrying a core type of
    its own — the SAME "a name isn't a type" reasoning as the single-Named
    case (CR 201.4), just requiring EVERY Or branch to be Named (a mixed
    Or with a bare/core-typed branch is never trusted here)."""
    assert _cheat_subjects_of("Agency Outfitter") == {""}


def test_cheat_into_play_untracked_origin_widening_bonus_gain():
    """ADR-0038 W6 endgame bonus gain (surfaced by the exile_top origin
    widening, NOT in the original 50 live_only sample — legacy misses it
    too): Xenagos, the Reveler's "[-6]: Exile the top seven cards of your
    library. You may put any number of creature and/or land cards from
    among them onto the battlefield" carries ``ChangeZone{Battlefield,
    origin: None, target: TrackedSetFiltered{filter: Or[Typed(Creature),
    Typed(Land)]}}`` — an ``exile_top`` sibling (now admitted by the
    origin widening) feeding a put whose OWN target filter names BOTH
    Creature and Land directly (unlike Archdruid's Charm's phase-collapsed
    modal, there is no swallowed "otherwise" branch here — the card
    genuinely, unconditionally allows creature cards too), so
    ``cores = {"Creature", "Land"}`` is not ``<= {"Land"}`` and the arm
    fires — the SAME multi-type Bribery-class reasoning Eternal Dominion's
    "artifact, creature, enchantment, or land" carve-out already
    established. CR 400.7."""
    assert _cheat_subjects_of("Xenagos, the Reveler") == {"Creature"}


@pytest.mark.parametrize(
    "name",
    ["Talon Gates of Madara", "Boreas Charger", "Campus Renovation"],
)
def test_cheat_into_play_w6_endgame_shed_classes(name):
    """ADR-0038 W6 endgame sheds: three distinct legacy over-fires, none
    touching the widenings above (each correctly excludes on its own
    established gate):

    * Talon Gates of Madara — "{4}: Put this card from your hand onto the
      battlefield" is a LAND (Land — Gate) putting ITSELF via a bare
      ``SelfRef`` target — no core/subtype filter at all (a self-reference,
      not a type search — the genuine no-type-evidence self-put shape;
      Urban Retreat and Zareth San's "Put this card from your hand onto
      the battlefield" activated ability share the identical ``SelfRef``
      shape, unpinned here for brevity).
    * Boreas Charger — "Search your library for a number of Plains cards...
      put one of them onto the battlefield tapped" is a LAND search+put
      (extra_land_drop's territory, CR 205.3i); phase additionally drops
      the Plains subtype to an untyped filter, but the verdict (land, not a
      cheat) holds either way.
    * Campus Renovation — "Return...an artifact or enchantment card from
      your graveyard to the battlefield" is reanimation (``origin:
      'Graveyard'``, checklist #2, CR 400.7), NOT this lane; the card's
      separate "Exile the top two cards...you may play those cards" is an
      impulse-draw CAST permission (``GrantCastingPermission``), not a
      "without casting" put either (CR 601 — playing the card still uses
      normal casting/playing rules).
    """
    assert "cheat_into_play" not in _keys(name)


def test_cheat_into_play_warp_granting_is_not_a_cheat():
    """ADR-0038 W6 endgame shed: Tannuk, Steadfast Second's "Artifact cards
    and red creature cards in your hand have warp {2}{R}" is a legacy
    over-fire on a THEMATIC membership hunch (the deleted live-path
    detector's own comment: "a commander handing out warp is a cheat deck
    wanting fat creatures + cheat enablers"), not a mechanical match.
    CR 702.185a: Warp is an alternative CAST cost ("You may cast this card
    from your hand by paying [cost] rather than its mana cost") — the card
    still goes on the stack and is CAST, the opposite of CR 110.2/400.7's
    "put onto the battlefield WITHOUT casting it." No ``ChangeZone``/
    ``RevealUntil``/tutor node exists anywhere in Tannuk's tree; the
    warp grant is a pure static ``AddKeyword`` modification."""
    assert "cheat_into_play" not in _keys("Tannuk, Steadfast Second")


# ── ADR-0039 W7 endgame: cheat_into_play PROMOTES (landfall gate met) ────────
# live_only == exactly the shed set: two scan-scope closers (ChooseOneOf
# branches, a Condition's else_ability — fields crosswalk.py's
# _EFFECT_CHILD_FIELDS never walks), one origin-trust widening (a
# reveal_until sibling + explicit enters_under: You), six ledgered bridges
# (bridge_ledger.py), and the remaining live_only cards are all CR-grounded
# adjudicated sheds. CR 601.2 (casting) / CR 110.4a (permanent card) / CR
# 305.1 (playing a land is a special action, never a cast) / CR 201.1 (a
# card's name is a characteristic separate from CR 205.1's type line)
# throughout.


def test_cheat_into_play_choose_one_of_branch_arm():
    """Dr. Eggman's "Then each opponent faces a villainous choice — That
    player discards a card, or you may put a Construct, Robot, or Vehicle
    card from your hand onto the battlefield" — the SECOND ``ChooseOneOf``
    branch is a genuine Hand-origin cheat (CR 701.55a villainous choice; CR 601.2/400.7
    the cheat itself); the shared effect walk reads the branch, so the
    top-level ChangeZone arm sees it (served LOW by ``extract_signals``: the
    choice is the opponent's, CR 701.55a)."""
    assert _cheat_subjects_of("Dr. Eggman") == {"Artifact", "Creature"}


def test_cheat_into_play_negated_reveal_else_arm():
    """Impromptu Raid: "Reveal the top card of your library. If it isn't a
    creature card, put it into your graveyard. Otherwise, put that card
    onto the battlefield." — phase structures the BATTLEFIELD put on the
    GRAVEYARD branch's own ``else_ability`` field, which the shared effect
    walk reads into ``unit.effects``; fix (e) (``_put_condition_types``) reads
    the inner (un-negated) ``RevealedHasCardType`` as the else branch's
    Creature type evidence (the branch runs exactly when that check holds)."""
    assert _cheat_subjects_of("Impromptu Raid") == {"Creature"}


def test_cheat_into_play_reveal_until_you_enters_arm():
    """Telemin Performance: "Target opponent reveals cards from the top of
    their library until they reveal a creature card... then you put the
    creature card onto the battlefield under your control" — a SEPARATE
    ``ChangeZone`` sentence trailing the ``RevealUntil`` (unlike fix (d)'s
    own ``kept_destination`` reads); :func:`_cheat_reveal_until_you_enters_
    put` trusts the None origin ONLY when the put ALSO carries an explicit
    ``enters_under: You`` marker, reading its type evidence off the
    ``RevealUntil`` sibling's own Creature filter."""
    assert _cheat_subjects_of("Telemin Performance") == {"Creature"}


def test_an_aura_put_beside_each_token():
    """ "For each of those tokens, you may put an Aura card from your hand and/or
    graveyard onto the battlefield attached to it" (Liberated Livestock): phase types
    the put since v0.148.0, so the kind is the Aura's own card type."""
    assert _cheat_subjects_of("Liberated Livestock") == {"Enchantment"}


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        (
            "Divergent Transformations",
            {""},
        ),  # "its controller reveals...puts...battlefield"
        (
            "Círdan the Shipwright",
            {""},
        ),  # "who received no votes may put...battlefield"
        (
            "Vaevictis Asmadi, the Dire",
            {""},
        ),  # "who sacrificed...reveals...puts...battlefield"
        (
            "Collision of Realms",
            {""},
        ),  # "who shuffled...reveals...then puts...battlefield"
        ("Guild Feud", {""}),  # "You do the same with the top three cards..."
    ],
)
def test_cheat_into_play_bridge_player_prefix(name, subjects):
    """``cheat_player_prefix_battlefield_put`` (bridge_ledger.py): a
    swallowed leading-subject clause ("its controller reveals...", "who
    received no votes may put...", "you do the same with...") parks the
    WHOLE reveal-then-put sentence as an opaque ``Unimplemented`` — phase's
    clause grammar has no token yet for a referent/relative-clause before
    the imperative (task #82's ``_PLAYER_PREFIX``). CR 601.2/400.7."""
    assert _cheat_subjects_of(name) == subjects


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        (
            "Matter Reshaper",
            {""},
        ),  # dropped "if it's a permanent card w/ mv<=3" condition
        (
            "Eladamri, Korvecdal",
            {""},
        ),  # dropped "if you reveal a creature card" condition
        ("Empty the Laboratory", {""}),  # RevealUntil filter/count emptied (dynamic X)
        (
            "Wakanda Forever!",
            {""},
        ),  # Dig collapses the battlefield/hand modal to Hand only
        ("Game Preserve", {""}),  # symmetric put clause has zero node past RevealTop
        ("Green Sun's Twilight", {""}),  # X-gated destination swallowed into 'choose'
    ],
)
def test_cheat_into_play_bridge_dropped_clause(name, subjects):
    """``cheat_dropped_clause_zero_residue`` (bridge_ledger.py): GLOSSARY.md's
    third residue class — the tree HAS nodes, just degraded (an emptied
    filter/count, a swallowed condition with zero residue, or the reveal/
    put mechanism itself never becoming a node). CR 601.2/400.7."""
    assert _cheat_subjects_of(name) == subjects


def test_cheat_into_play_reads_curse_of_misfortunes_typed_search():
    """Curse of Misfortunes' "search your library for a Curse card … put it onto
    the battlefield attached to that player": since phase v0.131.0 the
    SearchLibrary filter is a typed Enchantment — Curse (empty before, served by
    ``cheat_dropped_clause_zero_residue``), so the put names its card type."""
    assert _cheat_subjects_of("Curse of Misfortunes") == {"Enchantment"}


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        ("Chaos Mutation", {""}),
        ("Chaotic Transformation", {""}),
    ],
)
def test_cheat_into_play_bridge_kept_destination_misparse(name, subjects):
    """``cheat_kept_destination_hand_misparse`` (bridge_ledger.py): a
    ``RevealUntil`` whose revealer and putter are DIFFERENT actors ("its
    controller reveals... puts that card onto the battlefield") mis-parses
    ``kept_destination`` as 'Hand' — an upstream candidate; Telemin
    Performance shares the divergent-actor shape but is closed
    structurally instead (separate, correctly-typed ChangeZone node — see
    :func:`test_cheat_into_play_reveal_until_you_enters_arm`)."""
    assert _cheat_subjects_of(name) == subjects


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        ("Animal Magnetism", {""}),
        ("Selective Adaptation", {""}),
    ],
)
def test_cheat_into_play_bridge_choose_from_among(name, subjects):
    """``cheat_choose_from_among_graveyard_origin`` (bridge_ledger.py): a
    swallowed "choose a [type] card from among them" Unimplemented residue
    whose sibling Battlefield put carries a phase-side ``origin:
    'Graveyard'`` MIS-TAG (the actual source is the just-revealed LIBRARY
    pile — CR 400.7 zones don't reorder themselves), which the main arm's
    reanimation carve-out correctly-but-wrongly excludes."""
    assert _cheat_subjects_of(name) == subjects


def test_cheat_into_play_bridge_modal_mode_unsupported_qualifier():
    """``cheat_modal_mode_unsupported_qualifier`` (bridge_ledger.py): Ao,
    the Dawn Sky's modal parser diagnostic — phase can't structure a
    "total mana value 4 or less" qualifier on a "put any number of nonland
    permanent cards... onto the battlefield" mode, parking the WHOLE mode
    as ``Unimplemented(name='modal_mode_unsupported_qualifier')``."""
    assert _cheat_subjects_of("Ao, the Dawn Sky") == {""}


def test_cheat_into_play_bridge_synthetic_destiny():
    """``cheat_synthetic_destiny_delayed_reveal`` (bridge_ledger.py):
    Synthetic Destiny's delayed-trigger ``Unimplemented`` node is already
    re-decorated with concept 'reveal_until' (recovery-stage naming) but
    carries no typed ``kept_destination`` field — a raw-text destination
    read would be a NEW heuristic pattern invented for this one card."""
    assert _cheat_subjects_of("Synthetic Destiny") == {"Creature"}


@pytest.mark.parametrize(
    "name",
    [
        "Nissa, Steward of Elements",
        "Nissa, Who Shakes the World",
        "Druidic Satchel",
        "Gaea's Touch",
        "Urban Retreat",
        "Zareth San, the Trickster",
        "Zimone's Experiment",
    ],
)
def test_cheat_into_play_land_only_carve_out_sheds(name):
    """CR 305.1: playing a land is a special action, never a cast — a
    put restricted to Land is ramp (extra_land_drop), not a cheat, the
    SAME carve-out Boreas Charger/Talon Gates of Madara already join.
    Nissa, Steward of Elements's "0" ability names BOTH a land and a
    creature alternative, but phase's clause grammar swallows the "or a
    creature card..." half as an ``Unimplemented`` residue — the ONLY
    structurally-surviving condition is Land-only, so the never-guess gate
    correctly declines regardless (self-correcting once the grammar sprint
    lands the 'or' token: the structural arm would then see BOTH branches
    and fire on the creature one, no bridge needed here since the visible
    Land-only evidence alone is already excluded by design)."""
    assert "cheat_into_play" not in _keys(name)


def test_cheat_into_play_land_only_carve_out_rona():
    """Rona, Tolarian Obliterator's "exiles a card from their hand at
    random. If it's a land card, you may put it onto the battlefield under
    your control. Otherwise, you may cast it without paying its mana cost"
    — the ONLY branch that PUTS (rather than casts) a card is explicitly
    gated to Land (``condition: RevealedHasCardType(Land)``); the nonland
    branch is a free CAST (CR 601.2 — still goes on the stack), the
    opposite of "without casting." Excluded twice over: the origin gate
    (None isn't a trusted producer here) AND, even if trusted, the SAME
    Land-only condition the main arm's carve-out already excludes (CR
    305.1)."""
    assert "cheat_into_play" not in _keys("Rona, Tolarian Obliterator")


@pytest.mark.parametrize(
    "name", ["Auspicious Starrix", "Mitotic Manipulation", "Retraced Image"]
)
def test_cheat_into_play_name_or_bare_card_no_type_evidence_sheds(name):
    """A NAME-match-only or bare-'Card' filter carries ZERO type
    restriction (CR 201.1 — a card's name is its own characteristic,
    distinct from CR 205.1's type line; a bare 'Card' filter matches every
    card in the game, LANDS included) — trusting either as evidence would
    contradict the land carve-out design (Auspicious Starrix's mutate
    "exile...X PERMANENT cards" projects as an untyped 'Card' filter;
    Mitotic Manipulation's ``NameMatchesAnyPermanent`` and Retraced
    Image's "has the same name as a permanent" both carry zero
    type_filters). Never guess: genuinely too degraded to serve."""
    assert "cheat_into_play" not in _keys(name)


# ── cheat_into_play subjects: the cheated card type (2026-10-18) ─────────────


def test_cheat_into_play_subject_per_type_the_put_admits():
    """The subject is the cheated card TYPE, one signal per type the put
    admits: Jace, Multiverse Architect's -3 reveals until "a creature or
    planeswalker card" and puts it onto the battlefield — two signals."""
    assert _cheat_subjects_of("Jace, Multiverse Architect") == {
        "Creature",
        "Planeswalker",
    }
    assert _cheat_subjects_of("Identity Echo") == {"Creature", "Planeswalker"}
    assert _cheat_subjects_of("Kaalia of the Vast") == {"Creature"}


@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        # "an enchantment card with mana value 3 or less" (a core type).
        ("Zur the Enchanter", {"Enchantment"}),
        # "an Equipment card from your hand": subtype-only evidence names its
        # card type (CR 205.3g — Equipment is an artifact type).
        ("Stoneforge Mystic", {"Artifact"}),
        # "an Aura card from your hand" (CR 205.3h — an enchantment type).
        ("Academy Researchers", {"Enchantment"}),
    ],
)
def test_cheat_into_play_subject_reads_core_or_subtype(name, subjects):
    assert _cheat_subjects_of(name) == subjects


@pytest.mark.parametrize("name", ["Angel's Herald", "Kassandra, Eagle Bearer"])
def test_cheat_into_play_named_tutor_keeps_the_empty_subject(name):
    """A named tutor carries no type at all (CR 201.4 — a name isn't a type):
    the put names no single subject, so it keeps subject "" (any)."""
    assert _cheat_subjects_of(name) == {""}


@pytest.mark.parametrize(
    "name",
    [
        "Jace, Multiverse Architect",  # exiles a creature/planeswalker you control
        "Mass Polymorph",  # exiles all creatures you control
        "Synthetic Destiny",  # exiles all creatures you control
        "Identity Echo",  # exiles a creature/planeswalker you control
        "Proteus Staff",  # tucks a creature; its controller gets the put
        "Divergent Transformations",  # exiles two; each controller gets the put
        "Reality Scramble",  # tucks a permanent you own
        "Polymorph",  # destroys a creature; its controller gets the put
    ],
)
def test_wants_fodder_fires_on_a_polymorph(name):
    """wants_fodder: one ability both removes a permanent you control and puts
    a revealed or dug card onto the battlefield — the polymorph wants cheap,
    expendable bodies to transform."""
    assert ("wants_fodder", "you", "") in _idents(name)
    assert "cheat_into_play" in _keys(name)


@pytest.mark.parametrize(
    "name",
    [
        "Kaalia of the Vast",  # a hand cheat removes nothing
        "Zur the Enchanter",  # a tutor-and-put removes nothing
        "Sneak Attack",  # the sacrifice is a delayed trigger, not a transform
        "Ephemerate",  # a blink returns the same object
    ],
)
def test_wants_fodder_stays_off_other_cheats(name):
    assert "wants_fodder" not in _keys(name)


# ── batch 10: trigger-event / effect-tag / grant / P/T / static-mode ─────────


def test_creature_etb_trigger_arm():
    """CR 603.6a: Soul Warden's "Whenever another creature enters" watcher
    (controller null → you-scope) fires creature_etb; the SelfRef enters-draw
    (Elvish Visionary) is ETB value on itself, never a payoff engine."""
    assert ("creature_etb", "you", "") in _idents("Soul Warden")
    assert "creature_etb" not in _keys("Elvish Visionary")


@pytest.mark.parametrize("name", ["Panharmonicon", "Yarok, the Desecrated"])
def test_creature_etb_doubler_arm(name):
    """Arm 2 (the known-lossy-case improvement over the live byte mirror):
    a ``DoubleTriggers`` static whose ``EntersBattlefield`` cause covers
    creatures — Panharmonicon's ``[Artifact, Creature]``, Yarok's empty
    any-permanent form (Panharmonicon ruling 2021-03-19: "…causes a
    triggered ability of a permanent you control to trigger, that ability
    triggers an additional time")."""
    assert ("creature_etb", "you", "") in _idents(name)
    assert ("trigger_doubling", "you", "") in _idents(name)


def test_permanent_etb_generic_engine():
    """Amareth's "another permanent you control enters" (Permanent core +
    controller You — checklist #6) is permanent_etb, NOT creature_etb; Soul
    Warden's Creature core routes the other way."""
    assert ("permanent_etb", "you", "") in _idents("Amareth, the Lustrous")
    assert "creature_etb" not in _keys("Amareth, the Lustrous")
    assert "permanent_etb" not in _keys("Soul Warden")


def test_ltb_matters_fires_and_gates():
    """CR 603.6c: Luminous Phantom's LeavesBattlefield watcher fires. recall-
    completion b1 (ADR-0034): a SelfRef self-LTB VALUE trigger (Thalakos Seer —
    "when this leaves the battlefield, draw a card") NOW fires ``ltb_matters``
    scope "you" — there is no separate self_ltb lane, so live keys both self and
    other leaves on ltb_matters (verified live). The graveyard-ARRIVAL "from
    anywhere" watcher (Compost — CR 603.6c explicitly de-classifies it as an LTB
    ability) still never fires."""
    assert ("ltb_matters", "you", "") in _idents("Luminous Phantom")
    assert ("ltb_matters", "you", "") in _idents("Thalakos Seer")
    assert "ltb_matters" not in _keys("Compost")


def test_creature_cast_trigger_type_gate():
    """CR 701.5a: Beast Whisperer's creature-spell cast watcher fires scope
    "any"; Talrand's instant/sorcery Or-filter and Kambal's NONcreature
    filter (the ``{Non: Creature}`` negation is dropped, never flattened)
    stay out."""
    assert ("creature_cast_trigger", "any", "") in _idents("Beast Whisperer")
    assert "creature_cast_trigger" not in _keys("Talrand, Sky Summoner")
    assert "creature_cast_trigger" not in _keys("Kambal, Consul of Allocation")


def test_creature_cast_trigger_nested_emblem():
    """Garruk, Caller of Beasts's -7 ultimate "You get an emblem with
    'Whenever you cast a creature spell, ...'" carries the trigger def in
    a ``CreateEmblem`` effect's ``triggers`` list — the shared
    granted-trigger descent's ``CreateEmblem`` shape (ADR-0037/0038 W1
    batch-3, CR 701.5a)."""
    assert ("creature_cast_trigger", "any", "") in _idents("Garruk, Caller of Beasts")


def test_creature_cast_trigger_nested_token_grant():
    """Blink's Saga Chapter II/IV creates an Alien Angel token whose OWN
    static grants "Whenever an opponent casts a creature spell, ~ isn't a
    creature ..." — a ``GrantTrigger`` nested inside the Token effect
    inside the Chapter trigger's execute chain. Scope-blind by design
    (creature_cast_trigger hard-emits "any" regardless of who casts)."""
    assert ("creature_cast_trigger", "any", "") in _idents("Blink")


def test_creature_cast_trigger_nested_emblem_bonus_recall():
    """Ajani, Sleeper Agent's -6 emblem "Whenever you cast a creature or
    planeswalker spell, target opponent gets two poison counters." is the
    SAME CreateEmblem.triggers shape as Garruk — a genuine recall-
    completion the structural descent reaches beyond the residual
    live_only set (legacy's regex-based detection never structured this
    quoted emblem text at all, so it's a NEW crosswalk-only hit, not a
    role-mismatched over-fire — the Or-filter's Creature arm is a real
    creature-spell watch per CR 701.5a)."""
    assert ("creature_cast_trigger", "any", "") in _idents("Ajani, Sleeper Agent")


@pytest.mark.parametrize(
    "name",
    [
        "Boreal Outrider",
        "Communal Brewing",
        "Kozilek's Return",
        "Runadi, Behemoth Caller",
        "Volo, Itinerant Scholar",
        "Wildgrowth Archaic",
        "Glimpse of Nature",
    ],
)
def test_creature_cast_trigger_no_residue_synthesis(name):
    """Stage-A synthesis (ADR-0037/0038): "whenever you cast a[n] ...
    creature spell" phase re-templates as a REPLACEMENT effect on the
    entering creature (Boreal Outrider's SwallowedClause self-only
    collapse; Communal Brewing / Runadi / Wildgrowth Archaic's
    correctly-filtered replacement) or a ``CreateDelayedTrigger`` condition
    (Kozilek's Return's Eldrazi+CMC filter; Glimpse of Nature's "this
    turn" one-shot), or drops into a garbage placeholder node entirely
    (Volo's token-grant quote parse) — no shape the flat trigger-unit walk
    or the granted-trigger descent reaches.
    ``tree_synthesis._arm_creature_cast_trigger`` fills the gap from
    ``tree.oracle`` directly (CR 701.5a)."""
    assert ("creature_cast_trigger", "any", "") in _idents(name)


def test_opponent_cast_matters_recipient_gate():
    """Kambal's cast-player recipient (``valid_target Typed controller
    Opponent`` — checklist #5) fires scope "opponents"; the self-cast
    watcher (Beast Whisperer) stays out. (Phase B 2026-10-20: the symmetric
    "a player casts" punisher that hurts the caster — Eidolon of the Great
    Revel — fires too, ``punishes_triggering_caster``.)"""
    assert (
        "opponent_cast_matters",
        "opponents",
        "",
    ) in _idents("Kambal, Consul of Allocation")
    assert "opponent_cast_matters" in _keys("Eidolon of the Great Revel")
    assert "opponent_cast_matters" not in _keys("Beast Whisperer")


def test_opponent_cast_matters_nested_static_grant():
    """Hunting Grounds's Threshold-gated static grants "Whenever an
    opponent casts a spell, ..." — a REAL nested ``SpellCast`` trigger def
    inside the static ability's ``GrantTrigger`` modification, not
    surfaced as its own flat trigger unit. The ``iter_nested_trigger_defs``
    shared descent (:func:`is_opponent_cast_trigger_def`, ADR-0037/0038 W1
    batch-3) reaches it (CR 102.2/102.3)."""
    assert ("opponent_cast_matters", "opponents", "") in _idents("Hunting Grounds")


def test_opponent_cast_matters_nested_emblem_trigger():
    """Jace, Unraveler of Secrets's -8 ultimate "You get an emblem with
    'Whenever an opponent casts their first spell each turn, counter that
    spell.'" carries the trigger def in a ``CreateEmblem`` effect's
    ``triggers`` list — the shared descent's SECOND shape (CR 102.2/102.3;
    CR 605.4)."""
    assert (
        "opponent_cast_matters",
        "opponents",
        "",
    ) in _idents("Jace, Unraveler of Secrets")


def test_opponent_cast_matters_soulbond_no_residue_synthesis():
    """Stage-A synthesis (ADR-0037/0038): Thundering Mightmare's
    soulbond-paired "Whenever an opponent casts a spell, put a +1/+1
    counter on this creature" carries NO node at all — the static's
    ``SourceIsPaired`` condition parses, but ``modifications`` is a
    genuinely EMPTY list (phase drops the granted trigger text entirely,
    not even an Unimplemented placeholder). ``tree_synthesis.
    _arm_opponent_cast_matters`` fills the gap from ``tree.oracle`` (CR
    102.2/102.3)."""
    assert (
        "opponent_cast_matters",
        "opponents",
        "",
    ) in _idents("Thundering Mightmare")


def test_combat_damage_matters_kind_and_recipient():
    """CR 510.1b: Coastal Piracy's CombatOnly player-connect fires
    combat_damage_matters; a creature recipient (Serpentine Basilisk) and
    the any-damage connect (Hypnotic Specter) route elsewhere."""
    assert ("combat_damage_matters", "opponents", "") in _idents("Coastal Piracy")
    assert "combat_damage_matters" not in _keys("Serpentine Basilisk")
    assert "combat_damage_matters" not in _keys("Hypnotic Specter")


def test_damage_to_opp_matters_any_kind():
    """CR 120.3: Hypnotic Specter's ``damage_kind Any`` opponent-connect
    fires damage_to_opp_matters; Coastal Piracy's CombatOnly kind is the
    combat lane, not this one."""
    assert ("damage_to_opp_matters", "opponents", "") in _idents("Hypnotic Specter")
    assert "damage_to_opp_matters" not in _keys("Coastal Piracy")


# ADR-0038 W3 batch 2 unit 4 — the damage_to_opp_matters nested granted-
# trigger arm (damage_to_player_trigger_kind, one predicate over BOTH a
# top-level trigger and a nested GrantTrigger def — the opponent_cast_
# matters/connive precedent): a damage-connect payoff granted through an
# Aura (Snake Umbra, Helm of the Ghastlord), a card's own static
# (Serpent Generator's token grant), or a planeswalker ultimate emblem
# (Vraska, Scheming Gorgon).
@pytest.mark.parametrize(
    "name",
    [
        "Snake Umbra",
        "Helm of the Ghastlord",
        "Serpent Generator",
        "Vraska, Scheming Gorgon",
    ],
)
def test_damage_to_opp_matters_nested_grant_arm(name):
    assert ("damage_to_opp_matters", "opponents", "") in _idents(name)


# ADR-0038 W3 batch 2 unit 4 — a SANCTIONED byte-identical mirror of the
# deleted DAMAGE_TO_OPP_MATTERS_REGEX (CR 119.3/510.1c): covers the tail
# phase can't structure as a ``deals_damage`` trigger — an Unknown-mode
# trigger (Talon of Pain), a combat-damage trigger whose OWN effect ALSO
# deals damage to the same player in a LATER clause the non-greedy regex
# span reaches (Sword of War and Peace), and a direct ETB/ability damage
# BURST with no reactive trigger shape at all (Fanatic of Mogis, Gruesome
# Scourger, Meria's Outrider, Sycorax Commander's villainous choice,
# Emberwilde Captain's monarch-punish, Magebane Lizard's noncreature-cast
# punisher, Bloodfeather Phoenix's cast-payoff, Asgardian Inspiration's
# noncombat-damage payoff, Arm with Aether's grant, Sorcerer Class's Class
# level, Stormbreath Dragon's monstrosity trigger, Tandem Lookout's
# soulbond grant, Vraska Swarm's Eminence's counter payoff).
@pytest.mark.parametrize(
    "name",
    [
        "Talon of Pain",
        "Sword of War and Peace",
        "Fanatic of Mogis",
        "Gruesome Scourger",
        "Meria's Outrider",
        "Sycorax Commander",
        "Emberwilde Captain",
        "Magebane Lizard",
        "Bloodfeather Phoenix",
        "Asgardian Inspiration",
        "Arm with Aether",
        "Sorcerer Class",
        "Stormbreath Dragon",
        "Tandem Lookout",
        "Vraska, Swarm's Eminence",
    ],
)
def test_damage_to_opp_matters_mirror_fallback(name):
    assert ("damage_to_opp_matters", "opponents", "") in _idents(name)


def test_damage_to_opp_matters_planeswalker_recipient_beyond_legacy_gain():
    """Hooded Blightfang's "Whenever a creature you control with deathtouch
    deals damage to a planeswalker, destroy that planeswalker" reaches a
    Planeswalker recipient — the SAME player-or-planeswalker reach
    combat_damage_matters already treats as "opponents" (Coastal Piracy's
    own docstring), read here via the nested tribal-source connect trigger.
    A genuine beyond-legacy recall gain (CR 120.3 / 510.1b), not an
    over-fire — legacy fires nothing damage-related for this card."""
    assert ("damage_to_opp_matters", "opponents", "") in _idents("Hooded Blightfang")


def test_second_spell_matters_constraint_arm():
    """The probe win (CR 603.2): Cori-Steel Cutter's SpellCast trigger
    carries ``constraint {NthSpellThisTurn, n: 2}`` — a clean structural
    read of the qualifier the old projection dropped. A bare SpellCast
    (Talrand) and the n=1 first-spell form (Alela, Cunning Conqueror) never
    fire."""
    assert ("second_spell_matters", "you", "") in _idents("Cori-Steel Cutter")
    assert "second_spell_matters" not in _keys("Talrand, Sky Summoner")
    assert "second_spell_matters" not in _keys("Alela, Cunning Conqueror")


def test_second_spell_matters_condition_arm():
    """The CONDITION form: Xerex Strobe-Knight's "Activate only if you've
    cast two or more spells this turn" is a ``YouCastSpellCountAtLeast
    count=2`` activation-restriction condition (CR 601)."""
    assert ("second_spell_matters", "you", "") in _idents("Xerex Strobe-Knight")


def test_second_spell_matters_static_condition_arm():
    """The static-continuous CONDITION form (b3 recall): Brightspear Zealot's
    "+2/+0 as long as you've cast two or more spells this turn" hangs a
    ``QuantityComparison`` over this turn's ``SpellsCast`` (GE 2) on a
    continuous ability — a spell-velocity payoff (CR 603.2). A "three or
    more spells" static (Arclight Phoenix — a broader velocity lane, not
    the second-spell counter) never fires."""
    assert ("second_spell_matters", "you", "") in _idents("Brightspear Zealot")
    assert "second_spell_matters" not in _keys("Arclight Phoenix")


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 3 (CR 603.2) — the OnlyIfQuantity replacement-
        # condition variant :func:`~mtg_utils._card_ir.crosswalk.
        # spell_velocity_static_two` now also accepts (identical comparator/
        # lhs/rhs shape to QuantityComparison): Effortless Master's ETB
        # "enters with two +1/+1 counters if you've cast two or more spells
        # this turn".
        "Effortless Master",
        # The per-node text bridge (:func:`~mtg_utils._deck_forge.
        # crosswalk_signals._second_spell_node_text`) for a ``ModifyCost``
        # static whose ordinal-count qualifier carries NO structured field at
        # all ("The second spell you cast each turn costs {N} less to cast").
        "Alisaie Leveilleur",
        "Highspire Bell-Ringer",
        "Monk Class",
        "Uthros Psionicist",
        "Raging Battle Mouse",
        # The SAME text bridge for an ETB trigger whose ordinal condition is
        # dropped entirely (Codespell Cleric — "if it was the second spell you
        # cast this turn").
        "Codespell Cleric",
    ],
)
def test_second_spell_matters_node_text_bridge(name):
    assert ("second_spell_matters", "you", "") in _idents(name)


def test_second_spell_matters_ordinal_any_player_text_bridge():
    """Erayo, Soratami Ascendant (CR 601 casting spells): "Whenever the
    fourth spell of a turn is cast, flip Erayo" is a kind-agnostic,
    ANY-PLAYER ordinal count phase parses as a bare ``Unknown``-mode trigger
    with no count qualifier at all — identical in shape to a plain
    spellcast trigger. The SAME per-node text bridge as the "you cast"
    forms above now also matches "of (a|each|that) turn is cast" (passive,
    no "you"), distinct enough from the werewolf transform condition and
    Ertai's Scorn's opponent-scoped discount that neither cross-matches
    (both lack an ordinal word). The legacy IR's own byte-mirror
    (``_SECOND_SPELL_MIRROR`` in ``_signals_ir.py``) fires the SAME way —
    pinned in ``tests/deck-forge/test_signals_effect_axes.py::
    test_spell_count_storm_widen``."""
    assert ("second_spell_matters", "you", "") in _idents("Erayo, Soratami Ascendant")


@pytest.mark.parametrize("name", ["Ertai's Scorn", "Call of the Full Moon"])
def test_second_spell_matters_excludes_unrelated_two_spells_text(name):
    """Two legacy over-fires the ``"cast two or more spells"`` bare-text regex
    catches but which are NOT the spell-velocity build-around (ADJUDICATED
    SHEDS, ADR-0038 W3 batch 3): Ertai's Scorn's cost reduction counts the
    OPPONENT's spell count (``SpellsCast scope=Opponents``), excluded by
    :func:`~mtg_utils._card_ir.crosswalk.spell_velocity_static_two`'s own
    Controller-scope gate (a documented b3 design boundary, not this session's
    call); Call of the Full Moon's "if a player cast two or more spells LAST
    turn" is the Innistrad werewolf day/night TRANSFORM condition (CR 603.4
    intervening-if + CR 712 Transform) — a normal triggered ability with an
    unrelated mechanic that merely shares the word "spells", never a spell-
    velocity payoff. The narrower "<ordinal> spell YOU CAST (each|this) turn"
    node-text bridge never matches either card's actual wording."""
    assert "second_spell_matters" not in _keys(name)


@pytest.mark.parametrize(
    "name", ["Werewolf Ransacker", "Krallenhorde Howler", "Howlpack Alpha"]
)
def test_second_spell_matters_excludes_werewolf_transform_class(name):
    """ADR-0038 W3 batch 4 — re-verified representatives of the ~32-card
    Innistrad werewolf TRANSFORM-back-face class (CR 603.4 intervening-if +
    CR 712 Transform), same ADJUDICATED-SHED family as Call of the Full
    Moon above: "At the beginning of each upkeep, if a player cast two or
    more spells last turn, transform this creature." Legacy's bare
    ``"cast two or more spells"`` regex over-fires on all ~32; the crosswalk
    correctly excludes them on TWO independent grounds, not just wording
    luck: (1) the condition's qty counts ``window: LastTurn``, not
    :func:`~mtg_utils._card_ir.crosswalk.spell_velocity_static_two`'s
    required this-turn ``SpellsCast``; (2) the werewolf's OWN generated
    description never contains "you cast" or an ordinal word, so
    ``_second_spell_node_text`` doesn't match either. A genuine crosswalk
    precision gain over the legacy byte mirror, not an over-fire risk."""
    assert "second_spell_matters" not in _keys(name)


def test_xspell_matters_two_arms():
    """CR 107.3: Zaxara's ``HasXInManaCost`` cast-watcher predicate and
    Rosheen's ``XCostOnly`` mana restriction both fire; a spell that merely
    HAS {X} in its own cost (Hydroid Krasis) never does."""
    assert ("xspell_matters", "you", "") in _idents("Zaxara, the Exemplary")
    assert ("xspell_matters", "you", "") in _idents("Rosheen Meanderer")
    assert "xspell_matters" not in _keys("Hydroid Krasis")


def test_counter_control_stack_counter_only():
    """CR 701.6a: Counterspell's ``Counter {StackSpell}`` fires; the "can't
    be countered" permission statics (Vexing Shusher) are not a counter
    effect."""
    assert ("counter_control", "you", "") in _idents("Counterspell")
    assert "counter_control" not in _keys("Vexing Shusher")


def test_bounce_tempo_direction_gate():
    """CR 402.1: Unsummon's bounce of an unowned creature is tempo; the
    self-bounce value engine (Aviary Mechanic — subject controller You,
    checklist #2) never fires."""
    assert ("bounce_tempo", "you", "") in _idents("Unsummon")
    assert "bounce_tempo" not in _keys("Aviary Mechanic")


@pytest.mark.parametrize(
    "name",
    [
        "Abzan Devotee",  # SelfRef self-return from graveyard
        "Altar of the Wretched",  # SelfRef activated self-return
        "Aphetto Dredging",  # targeted "from your graveyard" recall
    ],
)
def test_bounce_tempo_excludes_graveyard_returns(name):
    """Phase emits a ZONE-LESS Bounce for graveyard-to-hand returns
    (phase_parse_bug [P21] — the InZone:Graveyard marker is dropped), so
    they are byte-shaped like battlefield tempo bounces. Two adjudicated
    gates restore the boundary: a SelfRef-subject veto (a self-return is
    recursion value, never tempo — also correct for battlefield self-bounce
    per the Aviary Mechanic gate) and the [P8]-precedent node-local
    description screen for targeted "from ... graveyard" recalls (CR 402.1
    vs 404.1: a graveyard return is recursion, not tempo)."""
    assert "bounce_tempo" not in _keys(name)


def test_bounce_tempo_gy_screen_keeps_live_positives():
    """The [P21] gates must not over-cut the live lane's members: a unit
    pairing a genuine tempo bounce with a graveyard recall in one description
    blob fires off the tempo half (Aether Helix — two bounce effects, so the
    single-bounce screen stands down)."""
    # v0.23.0 port (task #84): Aether Helix's recall half is now a typed
    # ChangeZone(origin: Graveyard), so the [P21] description screen stands
    # down structurally for the unit and the surviving Bounce node (the
    # genuine tempo half) fires — the single-bounce count screen is no
    # longer the mechanism that keeps it live.
    assert ("bounce_tempo", "you", "") in _idents("Aether Helix")


@pytest.mark.parametrize(
    "name",
    [
        # A permanent returning itself is your own permanent (CR 602.2,
        # 603.3a), the self-bounce the controller-You veto drops: it protects
        # or re-uses the card and answers nothing.
        "Blinking Spirit",
        "Batterskull",
        "Mtenda Griffin",
        "Shatterskull Charger",  # a recovered residue's "return it"
        # A dies trigger returning the dead object returns a card from the
        # graveyard (CR 700.4): recursion, not tempo.
        "Rancor",
        "The Scarab God",
        "Angelic Destiny",
    ],
)
def test_bounce_tempo_never_fires_for_a_card_returning_itself(name):
    assert "bounce_tempo" not in _keys(name)


def test_bounce_tempo_p21_empty_desc_residue_pinned():
    """FLIPPED at the v0.23.0 bump (task #84), per this pin's own
    instruction: the [P21] residue resolved UPSTREAM rather than via the
    Stage-3 supplement arm — phase now types the pay-to-return
    self-recursion family as a real ``ChangeZone(origin: Graveyard,
    destination: Hand, target: SelfRef)`` (Asgardian Inspiration), so no
    zone-less ``Bounce`` node exists for the arm to mis-read and
    ``bounce_tempo`` correctly stays silent for a self-recursion that was
    never tempo (CR 402.1 vs 404.1)."""
    assert "bounce_tempo" not in _keys("Asgardian Inspiration")


def test_power_double_typed_tag():
    """CR 613.4c: Unleash Fury's ``DoublePT mode=Power`` fires; a flat pump
    (Giant Growth — a ``Pump`` node, not a doubling tag) never does."""
    assert ("power_double", "you", "") in _idents("Unleash Fury")
    assert "power_double" not in _keys("Giant Growth")


@pytest.mark.parametrize("name", ["Snakeskin Veil", "Jump"])
def test_keyword_grant_target_single_target(name):
    """CR 613.1f: an ``AddKeyword`` whose affected is ``ParentTarget`` (the
    single-target tell) fires keyword_grant_target; a team anthem (Akroma's
    Memorial) is the team lanes' shape, not this one."""
    assert ("keyword_grant_target", "you", "") in _idents(name)


def test_keyword_grant_target_excludes_team_anthem():
    assert "keyword_grant_target" not in _keys("Akroma's Memorial")


def test_keyword_grant_target_trigger_threaded_target():
    """ADR-0038 W3 batch 4: the threaded-target walk (``It gains X`` idiom)
    now runs for TRIGGER-origin units too, not just abilities — Conquering
    Manticore's ETB "gain control of target creature ... Untap that
    creature. It gains haste" threads the GainControl's Typed target through
    the Untap/GenericEffect chain to the ParentTarget-affected haste static
    (the SAME shape as the ability-form idiom, just riding a GainControl
    producer effect first). Was a caller-side origin gate (``iter_
    single_target_grants`` only ran for ``unit.origin == "ability"``), not a
    missing accessor. CR 613.1f."""
    assert ("keyword_grant_target", "you", "") in _idents("Conquering Manticore")


def test_keyword_grant_target_tracked_set_of_targets():
    """phase v0.94.0: "target creature gets +3/+3, up to one other target
    creature gets +2/+2, … Those creatures gain vigilance" (Arm the Cathars)
    parses the grant's static as ``TrackedSet``-affected, not
    ``ParentTarget`` — the targets thread through the Pump chain. A
    ``PutCounterAll`` board filter feeding the same "those creatures" static
    (Ajani Goldmane's -1 loyalty ability) is no target, so it stays out. CR 115.1 / 613.1f."""
    assert ("keyword_grant_target", "you", "") in _idents("Arm the Cathars")
    assert "keyword_grant_target" not in _keys("Ajani Goldmane")


@pytest.mark.parametrize(
    "name", ["Chariot of the Sun", "Infuse with Vitality", "Balloon Stand"]
)
def test_keyword_grant_target_kept_mirror_fallback(name):
    """ADR-0038 W3 batch 4: three phase-parse-loss residues with NO
    AddKeyword node anywhere for the grant — Chariot of the Sun's "gains
    flying and has base toughness 1" drops the AddKeyword modification
    silently (only SetToughness survives); Infuse with Vitality's "gains
    deathtouch and \"...\"" and Balloon Stand's modal Visit branch are both
    entirely ``Unimplemented``/unparsed. Recovered by the deleted SWEEP
    detector's exact regex, scanned whenever keyword_grant_target hasn't
    already fired structurally (the legacy's own residue path). CR 613.1f."""
    assert ("keyword_grant_target", "you", "") in _idents(name)


def test_keyword_grant_target_kept_mirror_protection_choice():
    """ADR-0038 W3 batch 4: Giver of Runes' "Another target creature you
    control gains protection from colorless or from the color of your
    choice" is a modal ``ChooseOneOf`` the flat/deep threaded-target walks
    don't descend into (widening the SHARED ``iter_threaded_target_statics``
    helper to follow ``ChooseOneOf.branches`` corpus-verified WRONG — it
    over-fired on 6 "target creature gains your choice of KEYWORD1 or
    KEYWORD2" modal cards legacy does NOT recognize, e.g. Apostle's
    Blessing/Angelic Intervention/Practiced Offense). The kept-mirror text
    fallback recovers Giver of Runes narrowly (its literal "target creature
    you control gains protection" prefix) without that structural widening
    or its over-fire. CR 613.1f."""
    assert ("keyword_grant_target", "you", "") in _idents("Giver of Runes")


def test_keyword_grant_target_reanimate_with_haste_beyond_legacy_gain():
    """ADR-0038 W3 batch 4 adjudicated GAIN: Yggdrasil, Rebirth Engine's
    "Put a creature card exiled with Yggdrasil onto the battlefield under
    your control. It gains haste until end of turn." is a genuine CR
    613.1f single-target keyword grant to the just-reanimated creature (the
    threaded-target walk already covered this ability-origin shape before
    this batch); legacy's OLD arm never recognized the exile-zone target
    filter. Pinned as an intentional beyond-legacy precision gain, not a
    shed."""
    assert ("keyword_grant_target", "you", "") in _idents("Yggdrasil, Rebirth Engine")


def test_protection_grant_arms():
    """CR 702.16a/702.11a: Gods Willing's parameterized ``{Protection: …}``
    variant (the KEY is the keyword name) and Snakeskin Veil's hexproof
    single-target grant both fire; a non-protective grant (Jump — flying)
    never does."""
    assert ("protection_grant", "you", "") in _idents("Gods Willing")
    assert ("protection_grant", "you", "") in _idents("Snakeskin Veil")
    assert "protection_grant" not in _keys("Jump")


def test_all_creatures_kw_grant_symmetric_gate():
    """Concordant Crossroads' "All creatures have haste" (controller NULL —
    the symmetric global, checklist #5 → scope "any") fires; Levitation's
    "Creatures you control" is the your-team shape, not the symmetric one."""
    assert ("all_creatures_kw_grant", "any", "") in _idents("Concordant Crossroads")
    assert "all_creatures_kw_grant" not in _keys("Levitation")


def test_team_evasion_grant_generic_team_gate():
    """Levitation's team flying grant fires (CR 702.9); the chosen-type
    tribal grant (Cover of Darkness — an ``IsChosenCreatureType`` predicate
    fails the generic-team gate; the live path rides its mirror there —
    supplement tail) and the symmetric all-creatures grant (Concordant
    Crossroads) never fire."""
    assert ("team_evasion_grant", "you", "") in _idents("Levitation")
    assert "team_evasion_grant" not in _keys("Cover of Darkness")
    assert "team_evasion_grant" not in _keys("Concordant Crossroads")


@pytest.mark.parametrize(
    "name",
    [
        # ADR-0038 W3 batch 3: the BROADER team_evasion_grant forms — a
        # byte-identical port of live's own SANCTIONED kept-oracle mirror
        # (``_IR_KEPT_DETECTORS``), deliberately broader than the narrow
        # structural ``_is_team_creature_grant`` gate (subtype/color/power/
        # equipped-qualified + ONE-SHOT grants + the "can't be blocked"
        # AddStaticMode idiom, which carries no AddKeyword concept mapping
        # of its own). CR 702.9/702.13/702.28/702.31/702.36/702.111/
        # 702.118/509.1b (evasion ability definition).
        "Galerider Sliver",  # tribal: Sliver creatures you control have flying
        "Deepchannel Mentor",  # color: Blue creatures you control can't be blocked
        "Anikthea, Hand of Erebos",  # core-type: Other enchantment creatures
        "Delney, Streetwise Lookout",  # power-qualified can't-be-blocked
        "Dread Charge",  # one-shot color-qualified can't-be-blocked
        "Agility Bobblehead",  # one-shot activated-ability can't-be-blocked
        "Dalakos, Crafter of Wonders",  # Equipped-qualified team grant
    ],
)
def test_team_evasion_grant_broader_kept_mirror(name):
    """ADR-0038 W3 batch 3: team_evasion_grant's kept-oracle mirror recovers
    the tribal/color/core-type/power/equipped/one-shot/can't-be-blocked
    forms the narrow structural gate above deliberately excludes (that gate
    stays scoped to the fully-generic continuous team anthem). Verified
    against the real Card IR this session; each card's phase records
    are stored in the card snapshot."""
    assert ("team_evasion_grant", "you", "") in _idents(name)


def test_aura_equip_kw_grant_subgroup_gate():
    """Rashel's "Auras you control have exalted" (Subtype Aura + controller
    You) fires; the name-scoped controller-null Equipment cycle (Shield of
    Kaldra) and the equipped-CREATURE recipient grant (Cori-Steel Cutter's
    haste — no Aura/Equipment subtype on the affected filter) never fire the
    subject-less ident. (Phase B 2026-10-20: a suit-up recipient's keyword
    rides as a subject — Shield of Kaldra's "Equipped creature has
    indestructible" is ``aura_equip_kw_grant|you|indestructible``;
    ``tests/mtg-utils/test_lane_gaps_keyword_grants.py``.)"""
    assert ("aura_equip_kw_grant", "you", "") in _idents("Rashel, Fist of Torm")
    assert ("aura_equip_kw_grant", "you", "") not in _idents("Shield of Kaldra")
    assert ("aura_equip_kw_grant", "you", "") not in _idents("Cori-Steel Cutter")


def test_base_pt_set_set_and_switch_arms():
    """CR 613.4b/613.4d: Polymorphist's Jest (SetPower+SetToughness on one
    mod site) and Merfolk Thaumaturgist (``SwitchPT``) fire scope "any"."""
    assert ("base_pt_set", "any", "") in _idents("Polymorphist's Jest")
    assert ("base_pt_set", "any", "") in _idents("Merfolk Thaumaturgist")


def test_base_pt_set_animate_carve_out():
    """THE over-fire gate (live history): the mass land animator (Living
    Plane — a Land-cored affected filter) is a land_creatures_matter theme,
    never base_pt_set; a flat pump (Giant Growth) has no Set mods. ADR-0038
    W3 batch 4: the carve-out is TEXT-driven (Living Plane's "are 1/1
    creatures" names neither ``_BASE_PT_RAW_HOOK`` nor
    ``_BASE_PT_ANIMATE_HOOK``), not a core-type/subtype gate — see
    ``test_base_pt_set_self_transform_hooks`` for the SelfRef/artifact-target
    members a core-type gate previously dropped."""
    assert "base_pt_set" not in _keys("Living Plane")
    assert "base_pt_set" not in _keys("Giant Growth")


@pytest.mark.parametrize("name", ["Figure of Destiny", "Singing Tree"])
def test_base_pt_set_self_transform_hooks(name):
    """ADR-0038 W3 batch 4 (corpus re-measure): membership is TEXT-HOOK
    driven (``_BASE_PT_RAW_HOOK`` — a literal "base power"/"base toughness"),
    not subject-core-type driven — a prior cut blanket-excluded EVERY
    SelfRef site (Angel's Tomb/man-lands' carve-out), which also wrongly
    dropped Figure of Destiny's self-level-up cycle ("becomes a Kithkin
    Spirit with base power and toughness 2/2"). Singing Tree's "has base
    power 0" is a SINGLE stat (SetPower alone, no SetToughness) — CR
    613.4b's "and/or" covers it; a prior cut required BOTH stats present."""
    assert ("base_pt_set", "any", "") in _idents(name)


def test_base_pt_set_artifact_target_animate_hook():
    """ADR-0038 W3 batch 4: Ensoul Artifact's "Enchanted artifact is a
    creature with base power and toughness N/N in addition to its other
    types" is a TARGETED (not self) Artifact-cored site that DOES name a
    hook (both RAW and ANIMATE) — a prior cut's blanket Land/Artifact
    core-type exclusion dropped it too, conflating it with the TEXT-
    excluded mass animators (Living Plane, which names neither hook).
    CR 613.4b."""
    assert ("base_pt_set", "any", "") in _idents("Ensoul Artifact")
    assert ("base_pt_set", "any", "") in _idents("Riddleform")


def test_base_pt_set_excludes_object_stats_reference():
    """ADR-0038 W3 batch 4: Eldrazi Mimic's "change this creature's base
    power and toughness to that creature's power and toughness" is a
    DYNAMIC pair whose value Refs ANOTHER object's OWN Power/Toughness — a
    copy-stats idiom, not the toolbox's SCALAR dynamic form (Trench
    Gorger's exiled-card count DOES fire). The raw text still literally
    names "base power"/"base toughness", so the hook alone can't
    discriminate — pop-verified False against legacy."""
    assert "base_pt_set" not in _keys("Eldrazi Mimic")
    assert ("base_pt_set", "any", "") in _idents("Trench Gorger")


def test_base_pt_set_excludes_off_battlefield_gate():
    """ADR-0038 W3 batch 4: Grist, the Hunger Tide's "As long as ~ isn't on
    the battlefield, it's a 1/1 Insect creature in addition to its other
    types" (a Commander-eligibility marker) is gated by a condition negating
    on-battlefield presence — CR 613's layers apply to a permanent ON the
    battlefield, so an off-battlefield-only P/T set is never a genuine
    build-around; pop-verified False against legacy."""
    assert "base_pt_set" not in _keys("Grist, the Hunger Tide")


def test_base_pt_set_animate_effect_shape():
    """ADR-0038 W3 batch 6: Belligerent Yearling's "you may have ~'s base
    power become equal to that creature's power" trigger carries its base
    ``power`` as a DIRECT field on a top-level ``Animate`` effect — never
    decomposed into a SetPower modification at all, a distinct node shape
    from the sites-loop's SetPower/SetToughness pair. A power-ONLY set
    equal to ANOTHER object's power (not a full Eldrazi-Mimic-style
    power+toughness identity copy) still qualifies — CR 613.4b's
    "and/or"."""
    assert ("base_pt_set", "any", "") in _idents("Belligerent Yearling")


# ── ADR-0038 W5 tails: base_pt_set deep GenericEffect/CreateEmblem descent ──


def test_base_pt_set_modal_mode_ability_descent():
    """Storvald, Frost Giant Jarl's "Whenever ~ enters or attacks, choose
    one or both — Target creature has base power and toughness 7/7 ... /
    Target creature has base power and toughness 1/1 ..." — each MODAL
    mode's own ``S_mode_abilities.effect`` (a ``GenericEffect``) carries its
    OWN ``target`` field, self-contained per mode; the nested static's
    ``ParentTarget`` resolves through THAT mode's target, not the outer
    trigger's (which carries none). CR 613.4b / 700.2 (modal choice)."""
    assert ("base_pt_set", "any", "") in _idents("Storvald, Frost Giant Jarl")


def test_base_pt_set_create_emblem_statics_descent():
    """The Capitoline Triad's activated ability grants an emblem with
    "Creatures you control have base power and toughness 9/9" — a
    continuous ability living directly on ``CreateEmblem.statics``, no
    target/ParentTarget involved at all. CR 613.4b / 114.2 (emblems)."""
    assert ("base_pt_set", "any", "") in _idents("The Capitoline Triad")


def test_base_pt_set_create_emblem_trigger_descent():
    """Tezzeret the Schemer's -7 emblem grants a TRIGGERED ability ("At the
    beginning of combat on your turn, target artifact you control becomes
    an artifact creature with base power and toughness 5/5") — the
    ``GenericEffect`` lives under ``CreateEmblem.triggers[i].execute.
    effect``, arbitrarily deeper than the unit's own top-level effect
    chain the OLD single-level arm read. CR 613.4b / 114.2."""
    assert ("base_pt_set", "any", "") in _idents("Tezzeret the Schemer")


def test_base_pt_set_triggering_source_resolves():
    """Creepy Puppeteer's "you may have THAT creature's base power and
    toughness become 4/3" back-references the OTHER attacker from the SAME
    trigger event (``TriggeringSource``, CR 603.2) — a definite,
    resolvable subject, same footing as a SelfRef/Typed target."""
    assert ("base_pt_set", "any", "") in _idents("Creepy Puppeteer")


def test_base_pt_set_mismatched_scalar_reuse_not_excluded():
    """Sita Varma's "have the base power and toughness of each other
    creature you control become equal to Sita Varma's power" sets BOTH
    ``SetPowerDynamic`` AND ``SetToughnessDynamic`` to a Ref of the SAME
    ``qty=Power`` (never ``Toughness``) — a mismatched-quantity SCALAR
    reuse (CR 613.4b), not the full-identity "become a copy of that
    creature's power AND toughness" idiom :func:`refs_other_object_stats`
    excludes (see ``test_base_pt_set_excludes_object_stats_reference``,
    unaffected — Eldrazi Mimic's pair IS matched: Power->Power AND
    Toughness->Toughness). Legacy's own regex-based
    ``_recover_dynamic_base_pt_set`` (arm 6) names Sita Varma as a worked
    example of this exact idiom."""
    assert ("base_pt_set", "any", "") in _idents("Sita Varma, Masked Racer")


def test_base_pt_set_granted_ability_definition_descent():
    """Gigantoplasm's BecomeCopy-quoted granted ACTIVATED ability ("{X}: ~
    has base power and toughness X/X") carries its ``SetPowerDynamic``/
    ``SetToughnessDynamic`` pair on ``BecomeCopy.additional_modifications``'
    ``GrantAbility.definition.effect`` (a ``GenericEffect`` with
    ``affected=SelfRef``) — reached only by the deep ``iter_typed_nodes``
    descent, not the unit's own direct effect chain. CR 613.4b / 707
    (copy effects)."""
    assert ("base_pt_set", "any", "") in _idents("Gigantoplasm")


# ── ADR-0039 W7 endgame: base_pt_set structural closers (0 live_only) ──────


def test_base_pt_set_lastcreated_resolves():
    """Ultron, Artificial Malevolence's "create a token that's a copy of
    it. If the token isn't a creature, IT becomes a 2/2 Robot Villain
    creature in addition to its other types" — "the token"/"it"
    back-references the object the SAME ability just created via
    ``CopyTokenOf`` (``LastCreated``, CR 701.7a's create action combined
    with CR 608.2h's "the object as it exists" resolution rule) — a
    definite, resolvable subject, same footing as ``TriggeringSource``."""
    assert ("base_pt_set", "any", "") in _idents("Ultron, Artificial Malevolence")


def test_base_pt_set_empty_nested_description_falls_back_to_unit():
    """Displaced Dinosaurs' REPLACEMENT-origin static ("becomes a 7/7
    Dinosaur creature in addition to its other types") carries a typed
    SetPower/SetToughness pair whose OWN nested ``description`` is empty —
    the hook text lives only on the ENCLOSING unit's top-level
    description. CR 614.12 / 701.21a."""
    assert ("base_pt_set", "any", "") in _idents("Displaced Dinosaurs")


def test_base_pt_set_modal_doubly_nested_parent_target():
    """Sauron, Dino Devotee's "Turn People into Dinosaurs" mode ("Put a
    saurian counter on another target creature. It's a green Dinosaur with
    base power and toughness 5/5 for as long as it has a saurian counter
    on it."): a ``GenericEffect`` nested in the mode's ``sub_ability``
    chain, threaded by :func:`_iter_base_pt_modal_threaded_statics`.
    STRUCTURAL again since the v0.66.0 pin bump — v0.35.2 structured it,
    the v0.40.x parser rework regressed the clause to
    ``Unimplemented(name="it's")`` (bridged as
    ``base_pt_modal_its_clause_regressed`` at v0.45.0), and phase-rs/phase
    #7037 (v0.48.0) restored the mode body; the bridge row is deleted.
    CR 613.4b / 700.2."""
    assert ("base_pt_set", "any", "") in _idents("Sauron, Dino Devotee")


def test_base_pt_set_modal_its_clause_structural_no_residue():
    """The v0.45.0 regression's ``Unimplemented(name="it's")`` residue is
    gone at v0.66.0: the mode carries a typed SetPower/SetToughness
    modification suite (the shape the retired bridge's gap-check watched
    for) and no ``it's`` residue anywhere in the tree."""
    from mtg_utils._card_ir.crosswalk import iter_typed_nodes, tag_of

    tree = _tree("Sauron, Dino Devotee")
    tags = {tag_of(n) for u in tree.units for n in iter_typed_nodes(u.node)}
    assert {"SetPower", "SetToughness"} <= tags
    assert not any(
        tag_of(n) == "Unimplemented" and getattr(n, "name", None) == "it's"
        for u in tree.units
        for n in iter_typed_nodes(u.node)
    )


# ── ADR-0039 W7 endgame: base_pt_set ledgered bridges (bridge_ledger.py;
# convergence coverage lives in test_bridge_ledger.py — these are
# membership pins only) ─────────────────────────────────────────────────


@pytest.mark.parametrize(
    "name",
    [
        "Ambassador Blorpityblorpboop",  # "have ~'s base power become equal to..."
        "Tanazir Quandrix",  # "have ... become equal to ~'s power and toughness"
        "Unruly Krasis",  # "have ... become X/X"
    ],
)
def test_base_pt_set_bridge_have_become_residue(name):
    assert ("base_pt_set", "any", "") in _idents(name)


def test_base_pt_set_bridge_is_a_type_with_residue():
    """Circle of the Moon Druid's "Bear Form — During your turn, ~ is a
    Bear with base power and toughness 4/2." parks as a whole-clause
    ``Unimplemented`` residue (the conditional "During your turn" framing
    is the grammar frontier)."""
    assert ("base_pt_set", "any", "") in _idents("Circle of the Moon Druid")


# invariant: the base reads the size from phase's parked words, we from the typed node
def test_base_pt_set_mass_where_x():
    """Candlekeep Inspiration's "creatures you control have base power and
    toughness X/X, where X is the number of cards you own in exile and in
    your graveyard ...", typed by our own parser."""
    assert ("base_pt_set", "any", "") in _idents("Candlekeep Inspiration")


def test_base_pt_set_bridge_tk_sticker_parse_failure():
    """Cool Fluffy Loxodon's Unfinity Stickers "{TK}{TK}{TK}{TK}{TK} —
    Whenever a creature enters under your control, ~ becomes a 13/13
    Eldrazi creature in addition to its other types until end of turn"
    parks the WHOLE ability (cost and effect) as an opaque
    ``Unimplemented`` residue — phase's cost grammar has no ``{TK}``
    token."""
    assert ("base_pt_set", "any", "") in _idents("Cool Fluffy Loxodon")


def test_base_pt_set_each_equal_to_is_structural_at_v086():
    """Fractalize's "base power and toughness each equal to X plus 1" (CR
    613.4b): through v0.66.0 the ``SetPowerDynamic``/``SetToughnessDynamic``
    pair was dropped from the site (the ``base_pt_each_equal_to_dropped``
    ledgered bridge served it); phase v0.86.0 decomposes the scalar and the
    lane's dynamic-pair arm serves it with no bridge. Captain Rex Nebula, the
    bridge's other pin, regressed the other way at v0.86.0 — its whole "Crash
    Land — Whenever ~ deals damage …" trigger parks as an
    ``unrecognized_clause_head`` residue truncated to the trigger head, so no
    residue text carries the hook and the card is a logged loss, not a pin."""
    assert ("base_pt_set", "any", "") in _idents("Fractalize")


def test_base_pt_set_bridge_addpt_misattributed_typechange():
    """Goddric, Cloaked Reveler's Celebration static ("~ is a Dragon with
    base power and toughness 4/4, flying, and '{R}: Dragons you control
    get +1/+0 ...'") mis-decomposes as an AddPower/AddToughness pair
    carrying the SIBLING granted activated ability's OWN pump amounts
    instead of a SetPower/SetToughness pair for the type-change clause
    itself."""
    assert ("base_pt_set", "any", "") in _idents("Goddric, Cloaked Reveler")


def test_base_pt_set_bridge_becomecopy_no_pt_override():
    """Mindlink Mech's "becomes a copy of target nonlegendary creature ...,
    except it's 4/3, ..." BecomeCopy override drops with ZERO trace (no
    additional_modifications field at all)."""
    assert ("base_pt_set", "any", "") in _idents("Mindlink Mech")


def test_base_pt_set_bridge_becomecopy_excludes_clone_shell():
    """The standard clone-SHELL idiom ("becomes a copy of X, except it's
    0/0 and has this ability") shares the identical missing-
    additional_modifications gap as Mindlink Mech but is NOT a legacy
    base_pt_set member — the bridge's ``(?!0/0)`` negative lookahead
    excludes it by construction."""
    assert "base_pt_set" not in _keys("Mimeoplasm, Revered One")


def test_variable_pt_cda_gate():
    """CR 604.3 / 613.4a: Tarmogoyf's ``characteristic_defining`` static with
    ``SetDynamicPower`` fires scope "any"; a fixed-number set (Polymorphist's
    Jest) is base_pt_set, not the CDA lane."""
    assert ("variable_pt", "any", "") in _idents("Tarmogoyf")
    assert "variable_pt" not in _keys("Polymorphist's Jest")


def test_trigger_doubling_excludes_replacement_doublers():
    """Panharmonicon's ``DoubleTriggers`` static fires (see the doubler-arm
    test for the positive); Doubling Season's token/counter REPLACEMENT
    doublers (``quantity_modification`` nodes) are split lanes and never
    fire trigger_doubling."""
    assert "trigger_doubling" not in _keys("Doubling Season")


def test_trigger_doubling_granted_static_recovery():
    """Stage-A recovery (ADR-0038): Dungeon Delver's "Commander creatures
    you own have 'Room abilities of dungeons you own trigger an additional
    time.'" lands as a ``GrantStaticAbility`` node phase doesn't decompose
    further (no ``DoubleTriggers`` mode exists to read) — read structurally
    off the grant's own raw text (CR 603.2)."""
    assert ("trigger_doubling", "you", "") in _idents("Dungeon Delver")


def test_trigger_doubling_granted_trigger_recovery():
    """The Masamune's Equip grant ("Equipped creature has 'If a creature
    dying causes a triggered ability of this creature or an emblem you own
    to trigger, that ability triggers an additional time.'") lands as a
    ``GrantStaticAbility`` node — the SAME structural read as Dungeon
    Delver, just granted via Equip instead of a Commander-creature anthem."""
    assert ("trigger_doubling", "you", "") in _idents("The Masamune")


def test_trigger_doubling_excludes_replacement_action_repeaters():
    """ADR-0034 shed: The Valeyard's "they face that choice an additional
    time" (a villainous-choice REPLACEMENT, CR 701.55c) and "you may vote an
    additional time" (a multi-vote REPLACEMENT, CR 701.38d) share the "an
    additional time" phrase with CR 603.2 trigger-doubling but neither
    clause contains the word "trigger" — a REPEATED ACTION, never a
    triggered-ability doubler. The old-IR's own broad ``\\ban additional
    time\\b`` fallback regex over-fires here; the crosswalk's tighter
    ``trigger(s) ... an additional time`` idiom correctly excludes it."""
    assert "trigger_doubling" not in _keys("The Valeyard")


@pytest.mark.parametrize("name", ["Warmonger Hellkite", "Juggernaut"])
def test_forced_attack_static_mode(name):
    """CR 508.1d: a ``MustAttack`` static fires scope "any" — the table-wide
    force (Warmonger Hellkite) AND the SelfRef drawback (Juggernaut, kept IN
    to match live)."""
    assert ("forced_attack", "any", "") in _idents(name)


def test_forced_attack_excludes_goad():
    """Goad is a distinct typed tag (CR 701.15a) — Disrupt Decorum stays in
    goad_makers, never forced_attack."""
    assert "forced_attack" not in _keys("Disrupt Decorum")


def test_forced_attack_structural_no_affected():
    """ADR-0038 W3 batch 3: a bare self-compulsion with NO ``affected``
    node at all (Kookus — "attacks this turn if able" flattened into a
    separate damage-punisher effect by legacy's regex cascade, but phase
    still structures a genuine MustAttack static) is a real forced_attack
    member — a beyond-legacy gain, CR 508.1d."""
    assert ("forced_attack", "any", "") in _idents("Kookus")


def test_forced_attack_excludes_self_must_attack_or_block():
    """ADR-0038 W3 batch 3 (CR 508.1d + CR 509.1c): Iron Golem / Khârn the
    Betrayer's OWN "attacks or blocks each combat if able" is a COMBINED
    self MustAttack+MustBlock static — legacy's project.py classifies this
    ``restriction``, never ``force_attack`` (two genuinely different CR
    rules, not one lane). Must NOT fire, structurally or via the text
    fallback."""
    assert "forced_attack" not in _keys("Iron Golem")
    assert "forced_attack" not in _keys("Khârn the Betrayer")


def test_forced_attack_grants_combo_not_excluded():
    """ADR-0038 W3 batch 3: Boros Battleshaper's GRANTED "up to one target
    creature attacks or blocks this combat if able" (an ``AddStaticMode``
    MustAttack+MustBlock combo delivered via a trigger to a TARGET,
    ``affected`` = ParentTarget, not SelfRef) is NOT the self-combo
    restriction above — legacy fires force_attack for it (the structural
    restriction override is project.py's card-level static reader only)."""
    assert ("forced_attack", "any", "") in _idents("Boros Battleshaper")


def test_forced_attack_excludes_last_created_token():
    """ADR-0038 W3 batch 3: Legion Warboss's MustAttack static affects
    ``LastCreated`` — the freshly-created Goblin token, not the card's own
    engine (phase's tags are position-relative post-producer-effect). Must
    NOT fire forced_attack for the card."""
    assert "forced_attack" not in _keys("Legion Warboss")


def test_forced_attack_text_idiom_fallback():
    """ADR-0038 W3 batch 3 (CR 508.1d): the bucket-B "attacks ... if able"
    text idiom (``_FORCE_ATTACK``, imported single-source from
    supplement.py's own clause-grammar recovery) — Ekundu Cyclops's "If a
    creature you control attacks, this creature also attacks if able"
    phase drops to a bare Unimplemented clause."""
    assert ("forced_attack", "any", "") in _idents("Ekundu Cyclops")


def test_forced_attack_nearest_opponent_idiom():
    """ADR-0038 W3 batch 3 (CR 508.1c): the "attack only the nearest
    opponent" directional-restriction idiom (``_FORCE_ATTACK_REF``,
    imported single-source from project.py's own card-level marker
    recovery) — Mystic Barrier."""
    assert ("forced_attack", "any", "") in _idents("Mystic Barrier")


def test_forced_attack_punisher_idiom():
    """ADR-0038 W3 batch 3 (CR 508.1d's requirement family): the "didn't
    attack this turn" PUNISHER idiom, scope "you" — Erg Raiders. Phase
    carries no node for a punishment triggered off a creature's PAST
    inaction (only the ``AttackedThisTurn`` state-check property)."""
    assert ("forced_attack", "you", "") in _idents("Erg Raiders")


def test_forced_attack_excludes_force_block():
    """ADR-0038 W3 batch 3 (CR 509.1c): Avalanche Tusker's "Whenever ~
    attacks, target creature ... blocks it this combat if able" is a
    dedicated ForceBlock provoke effect — "attacks" is only the trigger
    condition, "if able" binds to "blocks", not "attacks". Must NOT fire
    forced_attack."""
    assert "forced_attack" not in _keys("Avalanche Tusker")


def test_forced_attack_per_clause_force_block_gate():
    """ADR-0038 W3 batch 3: Magnetic Web carries BOTH a real team
    compulsion ("all creatures with magnet counters on them attack if
    able") AND a SEPARATE ForceBlock trigger ("... block that creature
    this turn if able") in the SAME card — the ForceBlock exclusion must
    be scoped per-CLAUSE, not whole-tree, or the real compulsion would be
    wrongly suppressed too."""
    assert ("forced_attack", "any", "") in _idents("Magnetic Web")


def test_forced_attack_excludes_force_block_named_referent():
    """ADR-0038 W3 batch 3 (CR 509.1c): Tolsimir, Midnight's Light's
    "target creature an opponent controls blocks THAT WOLF this combat if
    able" is the SAME ForceBlock idiom with a named-subtype back-reference
    instead of "that creature" — the exclusion pattern must generalize
    (any noun after "that"), not just the literal word "creature"."""
    assert "forced_attack" not in _keys("Tolsimir, Midnight's Light")


def test_forced_attack_excludes_created_token_compulsion():
    """ADR-0038 W3 batch 3: Furygale Flocking's created tokens "that
    attack that opponent this turn if able" carry the compulsion on a
    FRESH TOKEN, not the card's own engine — the SAME LastCreated-style
    exclusion the structural MustAttack arm applies, ported to the text
    idiom (Legion Warboss precedent). Must NOT fire forced_attack."""
    assert "forced_attack" not in _keys("Furygale Flocking")


def test_forced_attack_beyond_legacy_gains():
    """ADR-0038 W3 batch 3 (CR 508.1d): three MORE beyond-legacy gains
    legacy's per-effect-category-early-wins cascade masks (the whole
    ability resolves to an earlier-matching category before the
    compulsion tail ever reaches recovery) — Illusionist's Gambit
    ("restriction" swallows the additional-combat compulsion), Sizzling
    Soloist ("cant_block" swallows the single-target opponent compulsion),
    The Brothers' War (a Saga chapter's "Choose two target players" leads
    the sentence)."""
    assert ("forced_attack", "any", "") in _idents("Illusionist's Gambit")
    assert ("forced_attack", "any", "") in _idents("Sizzling Soloist")
    assert ("forced_attack", "any", "") in _idents("The Brothers' War")


@pytest.mark.parametrize("name", ["Fog", "Story Circle"])
def test_damage_prevention_effect_tag(name):
    """CR 615.1: a ``PreventDamage`` effect fires scope "you"."""
    assert ("damage_prevention", "you", "") in _idents(name)


def test_damage_prevention_excludes_protection_grant():
    """Gods Willing grants protection (CR 702.16a) — a different typed node,
    routed to protection_grant, never a PreventDamage read."""
    assert "damage_prevention" not in _keys("Gods Willing")


def test_damage_equal_power_fling_shape():
    """CR 120.3: Fling's ``DealDamage`` with a Power-qty ``Ref`` amount
    reaching ``{Any}`` fires; a fixed-amount ping (Prodigal Sorcerer) never
    does."""
    assert ("damage_equal_power", "you", "") in _idents("Fling")
    assert "damage_equal_power" not in _keys("Prodigal Sorcerer")


def test_damage_equal_power_or_and_player_recipient():
    """recall-completion b2 (ADR-0034): Brion Stoutarm throws a creature "to target
    player or planeswalker" — a Power-qty ``Ref`` DealDamage whose recipient is an
    ``Or`` CONTAINING a player. The ``_DEP_PLAYER_TAGS`` / Typed-Player read only saw
    a top-level player node; the Or/And recursion now reaches it (CR 120.3)."""
    assert ("damage_equal_power", "you", "") in _idents("Brion Stoutarm")


# NB: land_destruction stays KEPT (the batch-8 reclassification upheld) — the
# structural membership-gated arm reproduces the live 23-card set 23/23 but
# adds 2 non-byte-identical extras (Goblin Grenadiers, Orcish Settlers), so it
# fails the spec's byte-match condition for superseding the KEPT verdict.


# ── batch 10: the four adjudicated batch-9 follow-up fixes ────────────────────


def test_facedown_matters_manifest_dread_node():
    """Fix (a): the first-class ``ManifestDread`` node (CR 701.55) fires
    facedown_matters + facedown_makers (Abhorrent Oculus — live fires the
    pair; manifest dread both makes the face-down 2/2 and selects for the
    face-down theme)."""
    keys = _keys("Abhorrent Oculus")
    assert "facedown_matters" in keys
    assert "facedown_makers" in keys


def test_facedown_matters_plain_manifest_maker_stays_out():
    """The tag read keeps a plain Manifest/Cloak DOER (Cloudform — shares the
    ``facedown`` concept) out of the payoff arm."""
    assert "facedown_matters" not in _keys("Cloudform")
    assert "facedown_makers" in _keys("Cloudform")


def test_combat_trigger_boost_reads_nested_mod_sites():
    """Fix (b): Aethershield Artificer's begin-combat pump is a fully-typed
    ``AddPower``/``AddToughness`` mod site inside a ``GenericEffect`` (a
    static-role pump in the SAME unit, granularity a) — the engine fires."""
    assert ("combat_trigger_boost", "you", "") in _idents("Aethershield Artificer")


def test_combat_trigger_boost_keyword_only_grant_stays_out():
    """The nested-mod read is pump-gated: a combat-frame trigger conferring
    only KEYWORDS/other effects (Alela, Cunning Conqueror's opponent-turn
    spell trigger; no combat pump site) never fires."""
    assert "combat_trigger_boost" not in _keys("Alela, Cunning Conqueror")


def test_topdeck_stack_tracked_set_dig():
    """Fix (c): Ancestral Knowledge's ``PutAtLibraryPosition position=Top``
    over a ``TrackedSet`` fed by a SAME-unit Controller ``Dig`` (the tracked
    set IS your dug top-of-library — CR 401.4) fires topdeck_stack."""
    assert ("topdeck_stack", "you", "") in _idents("Ancestral Knowledge")
    assert ("topdeck_selection", "you", "") in _idents("Ancestral Knowledge")


def test_topdeck_stack_tracked_set_needs_own_dig():
    """The TrackedSet arm is Dig-joined per unit: Griptide's bounce-to-top
    REMOVAL (no Controller Dig sibling) still never fires."""
    assert "topdeck_stack" not in _keys("Griptide")


@pytest.mark.parametrize(
    "name",
    [
        "Nael, Avizoa Aeronaut",  # Dig(Controller)-fed ParentTarget
        "Scroll Rack",  # exile-from-hand-fed ExiledBySource
        "Mirror of Fate",  # ChangeZoneAll(Library)-fed TrackedSet
        "Mortuary",  # dies-trigger's own ParentTarget (no Dig at all)
        "Munda, Ambush Leader",  # Dig-only, no put node — sweep mirror
        "Leashling",  # activation-cost put, no Dig/put node — sweep mirror
    ],
)
def test_topdeck_stack_back_reference_widening(name):
    """ADR-0038 W3 batch 4 (draw-etb-tokens cluster): the back-reference
    widening (ParentTarget/TrackedSet/ExiledBySource + self-anchor "on top
    of your library" confirmation) and the legacy kept-mirror
    (``TOPDECK_STACK_SWEEP_REGEX``, card-level) recover the corpus-verified
    live_only set (CR 401.4) with zero genuine members lost."""
    assert ("topdeck_stack", "you", "") in _idents(name)


def test_topdeck_stack_nested_grant_descent():
    """Scion of Halaster's Background grants Commander creatures a
    replacement draw ("look at the top two ... other back on top") whose
    ``PutAtLibraryPosition`` lives inside ``GrantAbility.definition.
    sub_ability`` — the SAME ``.definition`` descent precedent
    :func:`_pump_scaling_lanes`' grant scan establishes for a granted mod site
    (CR 401.4)."""
    assert ("topdeck_stack", "you", "") in _idents("Scion of Halaster")


def test_topdeck_stack_opponent_library_excluded():
    """Cruel Fate's "target opponent's library" Dig carries a
    ``player=Controller`` field (the DIGGER, never the library owner —
    phase has no library-owner field at all) feeding a structurally
    byte-identical TrackedSet to a self top-stack; the self-anchor text
    check ("on top of YOUR library") correctly excludes it since the
    clause names "that player's library" instead (CR 401.4)."""
    assert "topdeck_stack" not in _keys("Cruel Fate")


def test_topdeck_stack_replacement_origin_excluded():
    """Library of Leng's discard-to-top REPLACEMENT ("you may put it on
    top of your library instead") is excluded — legacy's project.py never
    walks ``card.replacements`` for this concept at all (verified: no
    topdeck_stack Effect in ``old_ir_for``), so admitting it here would be
    an un-adjudicated beyond-legacy claim."""
    assert "topdeck_stack" not in _keys("Library of Leng")


def test_topdeck_stack_selection_idiom_excluded():
    """Telling Time's "look at 3, one to hand / one on top / one on
    bottom" is a Dig-only selection idiom with no separate put node and no
    sweep-mirror match ("on top of your library" but not "... in any
    order") — topdeck_selection's territory, not topdeck_stack's."""
    assert "topdeck_stack" not in _keys("Telling Time")


def test_topdeck_stack_reads_a_rolldie_result_row():
    """Loathsome Troll's d20 row "1-9 | Put this card on top of your library"
    is one of the effects the shared walk reads since it descends
    ``RollDie.results``: the same graveyard-to-top self-move Arashin Sovereign's
    and Moss-Pit Skeleton's dies triggers already fire on. (Pinned out before
    only because the walk didn't reach the row.)"""
    assert "topdeck_stack" in _keys("Loathsome Troll")


def test_target_player_draws_excludes_scoped_player_group_draw():
    """Fix (d): Academy Loremaster's "that player may draw" under an
    each-player draw-step trigger is a ``ScopedPlayer`` GROUP draw — the
    card_draw_engine each-arm, never a directed gift (the live routing to
    target_player_draws is the documented divergence)."""
    assert "target_player_draws" not in _keys("Academy Loremaster")
    assert ("card_draw_engine", "each", "") in _idents("Academy Loremaster")


# ── ADR-0038 W3 batch 6 (draw-etb-tokens cluster): target_player_draws ──────
# widening (158 both / 95 live_only, down from 145 — NOT YET PROMOTED, see
# ``_target_player_draws``'s docstring for the phrase-gate rationale).


def test_target_player_draws_widened_recipient_tags():
    """:data:`_TARGETED_DRAW_WIDENED_TAGS` — Lord of Tresserhorn's
    ``Typed(Opponent)`` ("target opponent draws two cards"), Call to
    Heel's ``ParentTargetController`` ("Its controller draws a card" off
    a bounced creature), Curse of Chaos's ``TriggeringPlayer`` (the
    attacking player draws), each verified same-clause via
    :data:`_TARGET_PLAYER_DRAW_PHRASE_RE`. CR 121.1."""
    assert ("target_player_draws", "any", "") in _idents("Lord of Tresserhorn")
    assert ("target_player_draws", "any", "") in _idents("Call to Heel")
    assert ("target_player_draws", "any", "") in _idents("Curse of Chaos")


def test_target_player_draws_excludes_trailing_unattributed_draw_bleed():
    """The phrase gate excludes a phase templating quirk: "Destroy target
    land. Its controller may search their library ... Draw a card." tags
    the trailing, textually-unattributed "Draw a card." sentence
    ``ParentTargetController`` even though that sentence never names a
    controller (CR 608.2h — an unattributed effect defaults to the
    caster, not the earlier clause's target). Price of Freedom / Cleansing
    Wildfire's own draw clause has no player-reference wording, so the
    same-clause phrase check correctly excludes it."""
    assert "target_player_draws" not in _keys("Price of Freedom")
    assert "target_player_draws" not in _keys("Cleansing Wildfire")


# ── ADR-0038 W5 tails: target_player_draws (95 → 75 live_only; NOT YET ──────
# PROMOTED — a Saga-chapter / modal-choice / vote / granted-ability-text
# residual class stays structurally unreachable, see the key's docstring
# for the full accounting). CR 121.1 throughout.


def test_target_player_draws_paired_scoped_player_idiom():
    """A ``ScopedPlayer`` recipient IS admitted when the SAME unit also owns
    an ``OriginalController``-tagged Draw — the "you and target
    opponent/that player each draw" idiom (phase splits it into TWO
    sibling Draw nodes, one per side). An UNPAIRED ``ScopedPlayer`` (no
    ``OriginalController`` sibling — Academy Loremaster's lone
    each-player-draw-step node, pinned above) stays group_hug_draw
    territory."""
    for name in (
        "Intellectual Offering",
        "Tenuous Truce",
        "Diviner Spirit",
        "Xyris, the Writhing Storm",
        "Black Widow, Intel Expert",
        "Sergeant John Benton",
    ):
        assert ("target_player_draws", "any", "") in _idents(name), name


def test_target_player_draws_any_recipient_tag():
    """The "you and X each draw" pairing idiom. Through phase v0.45.0 it was
    ONE collapsed ``Draw{target: Any}`` node (``Any`` admitted
    unconditionally in :data:`_TARGETED_DRAW_TAGS` — corpus-verified as the
    ONLY tag used for a ``Draw`` recipient, 6 hits, all this idiom). Since
    the v0.66.0 pin bump phase fails the compound subject CLOSED (v0.46.0
    #7003) into an ``Unimplemented(name="unbound_subject")`` residue whose
    description is the clause; recovery.py's "draw" ALLOWLIST token recovers
    it and the seam's ``OTHER_PLAYER`` mark ("you and … each draw") reads the
    direction — membership preserved either way."""
    for name in (
        "Karazikar, the Eye Tyrant",
        "Zurzoth, Chaos Rider",
        "Nelly Borca, Impulsive Accuser",
        "Cait, Cage Brawler",
        "Splinter, Aging Champion",
    ):
        assert ("target_player_draws", "any", "") in _idents(name), name


def test_target_player_draws_recovered_directed_residue():
    """A RECOVERED "draw" residue (recovery.py's ALLOWLIST token row) is
    admitted when its own truncated raw clause carries a direction word
    adjacent to "draws" with no "if"/"unless" boundary crossed — Forget's
    "draws as many cards as they discarded this way", Soldevi Sentry's
    "that player may draw a card"."""
    assert ("target_player_draws", "any", "") in _idents("Forget")
    assert ("target_player_draws", "any", "") in _idents("Soldevi Sentry")


def test_target_player_draws_recovered_residue_excludes_conditional_backref():
    """Faramir, Prince of Ithilien's "you draw a card if they didn't attack
    you that turn" names "they" as the subject of a CONDITION clause, not
    the drawer (the drawer is plainly "you", stated earlier in the SAME
    clause) — the "if"/"unless" boundary guard keeps it out."""
    assert "target_player_draws" not in _keys("Faramir, Prince of Ithilien")


def test_target_player_draws_recovered_residue_excludes_each_player_owner_scope():
    """A recovered "draw" residue whose owning unit carries
    ``player_scope: All`` (Grothama, All-Devouring's damage-scaled
    leaves-trigger) is the group_hug_draw synthesis arm's OWN territory,
    never a directed gift — the ``effect_owner_player_scope(...) == "All"``
    guard keeps it out regardless of stray direction pronouns in the raw
    ("sources they controlled" is a backref to the damage-dealers, not the
    drawer)."""
    assert "target_player_draws" not in _keys("Grothama, All-Devouring")
    assert ("group_hug_draw", "each", "") in _idents("Grothama, All-Devouring")


def test_target_player_draws_possessive_controller_phrase():
    """A ``\\w+'s (?:controller|owner)`` phrase alternative admits the
    OBJECT-possessive spelling of the same-clause attribution — "That
    creature's controller draws X cards" (Nin, the Pain Artist; Nessian
    Boar), "That spell's controller may draw a card" (Vex)."""
    assert ("target_player_draws", "any", "") in _idents("Nin, the Pain Artist")
    assert ("target_player_draws", "any", "") in _idents("Nessian Boar")
    assert ("target_player_draws", "any", "") in _idents("Vex")


def test_target_player_draws_bare_opponent_and_participle_player_phrases():
    """A bare ``(?:an|each) opponent`` alternative (no "target" prefix)
    admits Baleful Mastery's "an opponent draws a card" (a
    ``ChosenPlayer``-controller ``Typed`` node). A
    ``(?:that|the) (?:\\w+ )?player`` alternative admits a
    PARTICIPLE-modified back-reference — Breena, the Demagogue's "that
    attacking player draws a card", Norn's Decree's "the attacking player
    draws a card" (``TriggeringSourceController``)."""
    assert ("target_player_draws", "any", "") in _idents("Baleful Mastery")
    assert ("target_player_draws", "any", "") in _idents("Breena, the Demagogue")
    assert ("target_player_draws", "any", "") in _idents("Norn's Decree")


def test_target_player_draws_choose_player_phrase():
    """A standalone ``choose ... player ... draws`` alternative admits a
    SEQUENTIAL-choice recipient — Gluntch, the Bestower's "Choose a second
    player to draw a card." (a ``ChosenPlayer``-controller ``Typed`` node,
    the same structural shape as Baleful Mastery's opponent filter, just
    phrased as an explicit choice)."""
    assert ("target_player_draws", "any", "") in _idents("Gluntch, the Bestower")


def test_target_player_draws_parent_target_owner_tag():
    """``ParentTargetOwner`` (the OWNER, not controller, of a previously
    targeted object) joins :data:`_TARGETED_DRAW_WIDENED_TAGS` — Oft-Nabbed
    Goat's "its owner draws that many cards" (CR 121.1/608.2h, the
    object-chain analog of ``ParentTargetController``)."""
    assert ("target_player_draws", "any", "") in _idents("Oft-Nabbed Goat")


# ── ADR-0038 W6 endgame: target_player_draws (75 → 70 live_only; STILL NOT ──
# PROMOTED — 6 genuine "dropped clause" gaps remain, see the key's docstring
# for the full accounting). CR 121.1 / 701.38 throughout.


def test_target_player_draws_paired_widened_tag_idiom_no_text():
    """The paired admission bypasses the phrase gate entirely when the SAME
    unit owns a self-tagged Draw — Fall of the First Civilization and Love
    Song of Night and Day's Saga chapter I ("You and target opponent each
    draw two cards.") and Your Temple Is Under Attack's "Strike a Deal"
    mode all carry a synthetic/absent ``unit.node.description`` ("Chapter
    1", or nothing at all) the phrase gate can never match — the pairing
    itself proves directedness independent of any text."""
    for name in (
        "Fall of the First Civilization",
        "Love Song of Night and Day",
        "Your Temple Is Under Attack",
    ):
        assert ("target_player_draws", "any", "") in _idents(name), name


def test_target_player_draws_paired_controller_tag_idiom():
    """The self half of the pairing now also accepts the ordinary
    ``Controller`` tag, not just ``OriginalController`` — The Legend of
    Yangchen's "You may have target opponent draw three cards. If you do,
    draw three cards." pairs ``Typed``/``Controller`` (a Saga chapter II
    with the same synthetic-description gap as the cases above)."""
    assert ("target_player_draws", "any", "") in _idents("The Legend of Yangchen")


def test_target_player_draws_vote_per_choice_paired_descent():
    """A ``Vote`` ``per_choice_effect`` branch (CR 701.38) carrying BOTH a
    self-tagged Draw and a ``ScopedPlayer`` Draw is the SAME paired idiom
    nested one level deeper behind a vote outcome — Master of Ceremonies's
    "For each player who chose secrets, you and that player each draw a
    card." lives on a branch ``effect_concepts`` never reaches at all."""
    assert ("target_player_draws", "any", "") in _idents("Master of Ceremonies")


def test_target_player_draws_excludes_each_opponent_scoped_player_group():
    """An ``each opponent's draw step`` ``ScopedPlayer`` trigger (Malignant
    Growth) is the SAME unpaired-group territory as the ``each player``
    case (Academy Loremaster, pinned above) — no ``OriginalController``/
    ``Controller`` sibling, so it stays group_hug_draw territory, not a
    directed gift. Rites of Flourishing is the SAME each-player-draw-step
    idiom for completeness."""
    assert "target_player_draws" not in _keys("Malignant Growth")
    assert "target_player_draws" not in _keys("Rites of Flourishing")


def test_target_player_draws_excludes_replacement_symmetric_draw_cap():
    """Alms Collector's "instead you and that player each draw a card" is a
    REPLACEMENT rewrite (CR 614), not a forced gift — replacement units are
    skipped regardless of the paired wording inside them (same discipline
    as :func:`test_target_player_draws_excludes_replacement_tax`)."""
    assert "target_player_draws" not in _keys("Alms Collector")


def test_target_player_draws_excludes_may_have_you_draw_idiom():
    """ "Target opponent may have you draw a card" (Bane, Lord of Darkness;
    Combustible Gearhulk) names the OPPONENT as the CHOOSER, not the
    recipient — the drawer is still "you" (CR 121.1's recipient reads the
    ``Draw`` node's own target, not the ``may``-grant's chooser), so this
    stays a self-cantrip, never a directed gift."""
    assert "target_player_draws" not in _keys("Bane, Lord of Darkness")
    assert "target_player_draws" not in _keys("Combustible Gearhulk")


def test_target_player_draws_excludes_bled_leadership_vacuum():
    """Leadership Vacuum's trailing, textually-unattributed "Draw a card."
    sentence defaults to the caster (CR 608.2h) — the SAME bleed exclusion
    as :func:`test_target_player_draws_excludes_trailing_unattributed_draw_
    bleed`, just off a "Target player returns each commander..." lead-in
    instead of a "controller may" one."""
    assert "target_player_draws" not in _keys("Leadership Vacuum")


def test_target_player_draws_excludes_recovered_each_and_self_branches():
    """Mathise, Surge Channeler's d20 table recovers TWO "draw" residues —
    "Each player draws a card." (group, no directed-recipient word) and
    "You draw a card." (self, no directed-recipient word) — the seam marks
    neither ``OTHER_PLAYER``, so both correctly stay out."""
    assert "target_player_draws" not in _keys("Mathise, Surge Channeler")


def test_target_player_draws_widened_tag_modal_mode_description():
    """ADR-0039 grammar sprint (task #82) GRADUATED the former
    ``tpd_widened_tag_synthetic_desc`` bridge: Fatal Lore, Season of the
    Burrow, Ertai Resurrected, and Balor each carry a modal
    ``ParentTargetController``/``Typed`` Draw with NO self-tagged sibling
    to pair against AND no reachable clause text on the owning unit's own
    ``description`` (``None`` for a modal spell's per-mode entry, a
    synthetic trigger-condition label like "Whenever ~ attacks" for a
    modal trigger). Now served structurally:
    ``crosswalk.modal_mode_description`` reads the REAL per-mode English
    phase carries positionally (a modal spell's card-root
    ``modal.mode_descriptions``, paired with ``root.abilities`` by index;
    a modal trigger's ``execute.modal.mode_descriptions``, paired with
    ``execute.mode_abilities`` by an object-identity walk), and
    ``_widened_tag_phrase_match`` falls back to it wherever the unit-level
    field carries nothing usable."""
    for name in ("Fatal Lore", "Season of the Burrow", "Ertai Resurrected", "Balor"):
        assert ("target_player_draws", "any", "") in _idents(name), name


def test_target_player_draws_buried_grant_thief_of_existence():
    """ADR-0039 W7 BRIDGES wave: Thief of Existence's granted "target
    opponent draws a card" trigger lives inside a ``GrantAbility`` nested
    in the CASTING trigger's own effect chain (CR 603.6c) — invisible to
    ``effect_concepts("draw")``'s direct-chain-only read, but reachable via
    a buried-grant ``iter_typed_nodes`` descent (the SAME precedent
    ``opponent_discard`` already established for Mindlash Sliver/Dementia
    Sliver). A GENUINE structural closer, not a bridge — the buried node's
    tag already resolves through the pre-existing
    ``_TARGETED_DRAW_WIDENED_TAGS`` + phrase-gate logic unmodified."""
    assert ("target_player_draws", "any", "") in _idents("Thief of Existence")


def test_target_player_draws_wedding_ellipsis_repeat():
    """ADR-0039 grammar sprint (task #82) GRADUATED the former
    ``tpd_wedding_ellipsis_repeat`` bridge: The Wedding of River Song's
    "Then target opponent does the same" is now structured by a new
    ``clause_grammar`` verb (``ellipsis_repeat`` — the EXISTING "target
    opponent " subject-prefix peel lands dispatch on the bare "does the
    same" tail) plus a ``recovery.ALLOWLIST`` mapping to the real "draw"
    concept, read via a dedicated ``recovered_by == "ellipsis_repeat"``
    arm gated on the SAME-unit self-tagged Draw sibling (the "you and X
    each draw" pairing precedent, since the recovered node's raw carries
    no verb of its own)."""
    assert ("target_player_draws", "any", "") in _idents("The Wedding of River Song")


def test_target_player_draws_excludes_vote_council_self_payoff():
    """Vault 11: Voter's Dilemma's "if no creature got votes, each player
    draws a card" is a GROUP outcome (``All`` player_scope), not a Vote
    ``per_choice_effect`` branch at all — stays out via the SAME
    absent-text path as the modal cases above (no reachable clause text,
    no self-tagged pairing sibling)."""
    assert "target_player_draws" not in _keys("Vault 11: Voter's Dilemma")


# ── Batch 11: replacement-doubler cluster (§A) ────────────────────────────────


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Doubling Season", True),  # CreateToken replacement, Times 2, You
        ("Parallel Lives", True),
        ("Primal Vigor", True),  # symmetric no-owner-scope — beneficiary is you
        ("Hardened Scales", False),  # AddCounter event — the counter lane
        ("Vizier of Remedies", False),  # Minus reducer
    ],
)
def test_token_doubling_replacement_read(name, should_fire):
    """CR 614.1a + 111.1: a CreateToken replacement with an INCREASE
    quantity_modification is the token doubler; an AddCounter event or a
    reducer never fires. Case law (Doubling Season): two Seasons = four
    times the tokens."""
    assert (("token_doubling", "you", "") in _idents(name)) is should_fire


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Esix, Fractal Bloom", True),  # copies instead — no increase mod
        ("Chatterfang, Squirrel General", True),  # "plus that many Squirrels"
        ("Halving Season", False),  # an opponent's tokens, halved
    ],
)
def test_token_replacement_is_a_tokens_payoff(name, should_fire):
    """CR 614.1a + 111.1: any your-side CreateToken replacement only does
    something when you make tokens, so it is a tokens_matter carer of the
    token-maker avenue, doubler or not; only a real increase is token_doubling."""
    idents = _idents(name)
    assert (("tokens_matter", "you", "") in idents) is should_fire
    assert ("token_doubling", "you", "") not in idents


def test_token_doubling_co_fires_copy_and_matters():
    """Live ADR-0027 C5 co-fire reproduced: a token doubler forks token-copy
    spells and is a go-wide payoff — token_copy_makers + tokens_matter open
    alongside."""
    idents = _idents("Parallel Lives")
    assert ("token_copy_makers", "you", "") in idents
    assert ("tokens_matter", "you", "") in idents


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Xorn", {(("Treasure",), ())}),
        ("Academy Manufactor", {(("Clue", "Food", "Treasure"), ())}),
        # Two Class-level replacements, each an And[ClassLevelGE, TokenSubtype].
        ("Fisher's Talent", {(("Fish",), ()), (("Shark",), ())}),
        ("Stridehangar Automaton", {((), ("Artifact",))}),  # "artifact tokens"
        ("Doubling Season", {((), ())}),  # every token
    ],
)
def test_replacement_token_types(name, expected):
    """CR 614.1a: a CreateToken replacement's condition names the token kinds it
    replaces — subtypes (TokenSubtypeMatches) and core types
    (TokenCoreTypeMatches), read through And."""
    reads = {
        replacement_token_types(u.node)
        for u in _tree(name).units
        if u.origin == "replacement" and replacement_event_tag(u.node) == "CreateToken"
    }
    assert reads == expected


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Doubling Season", ((), ())),  # every token
        ("Primal Vigor", ((), ())),  # every player's tokens, yours among them
        (  # "three times that many" creature tokens
            "Ojer Taq, Deepest Foundation // Temple of Civilization",
            ((), ("Creature",)),
        ),
    ],
)
def test_token_doubler_kinds(name, expected):
    """CR 614.1a: a CreateToken replacement that raises the count is restricted
    to the kinds its condition names (``replacement_token_types``)."""
    assert token_doubler_kinds(_tree(name)) == (expected,)


@pytest.mark.parametrize(
    "name",
    [
        "Kaya, Geist Hunter",  # its -2 sets a doubler up: an effect, no kind
        "Xorn",  # one more Treasure, a rider phase gives no count change
        "Llanowar Elves",
    ],
)
def test_token_doubler_kinds_none(name):
    assert token_doubler_kinds(_tree(name)) == ()


@pytest.mark.parametrize(
    ("name", "fires", "never"),
    [
        # A typed token replacement cares about that kind's makers only
        # (CR 111.10a Treasure / 111.10b Food / 111.10f Clue): the served typed
        # payoff, never the bare tokens_matter that cares about Soldier makers.
        ("Xorn", {("treasure_matters", "you", "")}, {("tokens_matter", "you", "")}),
        (
            "Academy Manufactor",
            {
                ("clue_matters", "you", ""),
                ("food_matters", "you", ""),
                ("treasure_matters", "you", ""),
            },
            {("tokens_matter", "you", "")},
        ),
        # A creature-type token: the subject spelled the way token_maker spells it.
        (
            "Fisher's Talent",
            {("tokens_matter", "you", "Fish"), ("tokens_matter", "you", "Shark")},
            {("tokens_matter", "you", "")},
        ),
        ("Stridehangar Automaton", {("artifacts_matter", "you", "")}, set()),
        # A typed token-watching trigger (CR 111.10g Blood) and a typed token anthem.
        (
            "Gluttonous Guest",
            {("blood_matters", "you", "")},
            {("tokens_matter", "you", "")},
        ),
        # A typed TokenCreated trigger ("whenever you create a Blood token").
        (
            "Voldaren Bloodcaster",
            {("blood_matters", "you", "")},
            {("tokens_matter", "you", "")},
        ),
        (
            "Gleaming Overseer",
            {("tokens_matter", "you", "Zombie")},
            {("tokens_matter", "you", "")},
        ),
        # No subtype named: the bare payoff that cares about every token maker.
        ("Doubling Season", {("tokens_matter", "you", "")}, set()),
        ("Teysa Karlov", {("tokens_matter", "you", "")}, set()),
    ],
)
def test_typed_token_payoff_carries_its_subject(name, fires, never):
    idents = _idents(name)
    assert fires <= idents
    assert not (never & idents)
    if name != "Stridehangar Automaton":
        assert ("artifacts_matter", "you", "") not in idents


@pytest.mark.parametrize(
    ("name", "maker"),
    [
        ("Skrelv's Hive", ("token_maker", "you", "Mite")),  # Mite artifact creatures
        ("Currency Converter", ("treasure_makers", "you", "")),
        ("Erdwal Illuminator", ("clue_makers", "you", "")),  # investigate
        # A RollDie bullet phase parks as Unimplemented ("create a 1/1 white
        # Clown Robot artifact creature token"), recovered as a make_token.
        ("Circuits Act", ("token_maker", "you", "Robot")),
    ],
)
def test_artifact_token_maker_is_a_maker_not_an_artifacts_payoff(name, maker):
    """CR 205.3g: Treasure, Clue and the rest are artifact types, so these cards
    MAKE artifacts — the doer side, credited on their maker key. artifacts_matter
    is the payoff key the tuner reads as a card that cares about artifacts."""
    idents = _idents(name)
    assert maker in idents
    assert ("artifacts_matter", "you", "") not in idents


@pytest.mark.parametrize("name", ["Kappa Cannoneer", "Cranial Plating"])
def test_artifact_payoff_still_fires_artifacts_matter(name):
    """The payoff half of the split: a card that scales with or triggers on your
    artifacts (Kappa Cannoneer's artifact-enters trigger, Cranial Plating's
    "for each artifact you control") still fires artifacts_matter."""
    assert ("artifacts_matter", "you", "") in _idents(name)


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Doubling Season", True),  # AddCounter Times 2, Permanent/You
        ("Hardened Scales", True),  # Plus 1 — live counter_doubling co-fires
        ("Vorel of the Hull Clade", True),  # arm b: Double {Counters} effect
        ("Kalonian Hydra", True),  # arm c: triggered MultiplyCounter x2
        ("Vizier of Remedies", False),  # Minus — a REDUCER (M1M1 minus one)
        ("Parallel Lives", False),  # CreateToken event — the token lane
    ],
)
def test_counter_doubling_arms(name, should_fire):
    """CR 614.1a + 122.1: the AddCounter increase replacement (live's
    counter_doubling category is Times AND Plus — measured live parity:
    Hardened Scales carries both keys), the one-shot Double{Counters}
    (Vorel — the live byte-mirror's "phase mangles Vorel" complaint was
    STALE), and the triggered MultiplyCounter (Kalonian Hydra). Case law
    (Vorel): "essentially double the counters on the target"."""
    assert (("counter_doubling", "you", "") in _idents(name)) is should_fire


def test_counter_replace_bonus_increase_gate():
    """CR 614.1a: the increase gate IS the gate — Hardened Scales (Plus 1,
    valid_card Creature/You) and the Doubling Season co-fire arm fire;
    Vizier of Remedies' Minus never does. Case law (Hardened Scales): "that
    many plus one instead"."""
    assert ("counter_replace_bonus", "you", "") in _idents("Hardened Scales")
    assert ("counter_replace_bonus", "you", "") in _idents("Doubling Season")
    assert "counter_replace_bonus" not in _keys("Vizier of Remedies")


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Furnace of Rath", True),  # bare Double — every damage doubled
        ("Gisela, Blade of Goldnight", True),  # opponent-directed Double
        ("Gratuitous Violence", True),  # your-creatures source filter
        ("Blind Fury", True),  # creature-only Double still amplifies
        ("Palisade Giant", False),  # NO damage_modification — a shield
        ("Vizier of Remedies", False),  # not a DamageDone event
    ],
)
def test_damage_doubling_replacement_read(name, should_fire):
    """CR 614.1a + 120.3: a DamageDone replacement carrying an AMPLIFY
    damage_modification (Double/Triple/Plus — live's category includes the
    Torbran +N amplifiers, measured); the prevention/redirect shields carry
    no damage_modification and never fire."""
    assert (("damage_doubling", "you", "") in _idents(name)) is should_fire


def test_damage_doubling_direct_damage_co_fire_is_player_gated():
    """Live ADR-0027 C7 reproduced: a player-reaching doubler (Furnace —
    filterless; Gisela — opponent-side filter) co-fires direct_damage; the
    creature-only doubler (Blind Fury — ``damage_target_filter:
    "CreatureOnly"``) does not (measured live parity)."""
    assert ("direct_damage", "you", "") in _idents("Furnace of Rath")
    assert ("direct_damage", "you", "") in _idents("Gisela, Blade of Goldnight")
    assert "direct_damage" not in _keys("Blind Fury")


# ── Batch 11: damage-trigger cluster (§B) ─────────────────────────────────────


def test_damage_reflect_co_occurrence():
    """CR 603.2 + 120.3: Boros Reckoner's DamageReceived trigger + same-unit
    DealDamage fires; Phytohydra (a DealtDamage REPLACEMENT with a
    PutCounter execute — different node family) and Michiko (a DamageDone
    watcher) never do. Case law (Boros Reckoner): the reflected damage
    "isn't combat damage"."""
    assert ("damage_reflect", "you", "") in _idents("Boros Reckoner")
    assert "damage_reflect" not in _keys("Phytohydra")
    assert "damage_reflect" not in _keys("Michiko Konda, Truth Seeker")


def test_damage_reflect_delayed_trigger_recovery():
    """Stage-A recovery (ADR-0038): Arcbond's "Choose target creature.
    Whenever that creature is dealt damage this turn, it deals that much
    damage to each other creature and each player." creates a delayed
    trigger via ``CreateDelayedTrigger`` — the watcher (``DamageReceived``
    mode) lives on ``condition.trigger``, the resulting ``DamageAll``
    effect on a SIBLING ``effect`` field, never co-located the way a
    top-level trigger unit is. Read via the deep-walk fallback (CR 120.3)."""
    assert ("damage_reflect", "you", "") in _idents("Arcbond")


def test_damage_reflect_compound_subject_recovery():
    """Stage-A recovery (ADR-0038): Donna Noble's "Whenever ~ or a creature
    it's paired with is dealt damage, ~ deals that much damage to target
    opponent." carries a compound subject ("~ OR a creature it's paired
    with") that defeats phase's own trigger-mode derivation — the trigger's
    ``mode`` decorates as an ``Unknown`` variant wrapping the raw "is dealt
    damage" phrase rather than the native ``DamageReceived`` tag. Read
    directly off ``mode``/``execute``, bypassing the lossy
    ``_trigger_event`` normalization (CR 120.3)."""
    assert ("damage_reflect", "you", "") in _idents("Donna Noble")


def test_damage_reflect_granted_trigger_recovery():
    """Stage-A recovery (ADR-0038): Spiteful Sliver's "Sliver creatures you
    control have 'Whenever ~ is dealt damage, it deals that much damage to
    target player or planeswalker.'" lands as a ``GrantTrigger``
    modification on a static — the SAME ``mode``/``execute``-co-located
    shape a top-level trigger uses, just nested one level inside the
    grant (CR 120.3)."""
    assert ("damage_reflect", "you", "") in _idents("Spiteful Sliver")


def test_damage_to_you_punish_direction_gates():
    """CR 603.2 + 102.2/102.3: Michiko's DamageDone + valid_target
    {Controller} + Opponent-controlled valid_source fires (the live "no
    structural shape" comment was STALE); Boros Reckoner (DamageReceived)
    and Hypnotic Specter (target Opponent — the wrong direction) never do.
    Case law (Michiko): "One permanent is sacrificed each time an
    opponent's source deals damage"."""
    assert (
        "damage_to_you_punish",
        "opponents",
        "",
    ) in _idents("Michiko Konda, Truth Seeker")
    assert "damage_to_you_punish" not in _keys("Boros Reckoner")
    assert "damage_to_you_punish" not in _keys("Hypnotic Specter")


def test_combat_damage_to_creature_recipient_gate():
    """CR 510.1c: Serpentine Basilisk's CombatOnly Creature-recipient fires
    scope "any"; Seshiro's Player recipient routes to the player-connect
    lanes instead."""
    assert ("combat_damage_to_creature", "any", "") in _idents("Serpentine Basilisk")
    assert "combat_damage_to_creature" not in _keys("Seshiro the Anointed")


def test_tribe_damage_trigger_population_gate():
    """CR 510.1b: a YOUR-controlled creature POPULATION source (Seshiro's
    Snakes — subtype; Coastal Piracy's Creature core) reaching a player
    fires; a SelfRef single doer (Hypnotic Specter) and an
    opponent-controlled source (Michiko) never do (checklist #6 — the You
    gate on valid_source IS the lane)."""
    assert ("tribe_damage_trigger", "you", "") in _idents("Seshiro the Anointed")
    assert ("tribe_damage_trigger", "you", "") in _idents("Coastal Piracy")
    assert "tribe_damage_trigger" not in _keys("Hypnotic Specter")
    assert "tribe_damage_trigger" not in _keys("Michiko Konda, Truth Seeker")
    assert "tribe_damage_trigger" not in _keys("Serpentine Basilisk")


# ADR-0038 W3 batch 2 unit 6 — the tribe_damage_trigger nested granted-
# trigger / delayed-trigger-condition arm (damage_to_player_trigger_kind +
# _is_tribe_damage_source, the SAME two-tree-position walk damage_to_opp_
# matters uses): a Background's GrantTrigger (Feywild Visitor), a
# planeswalker loyalty ability's CreateDelayedTrigger.condition (Dovin,
# Jace Cunning Castaway, Kaito Shizuki, Vraska Golgari Queen), a Saga
# chapter (The Girl in the Fireplace), and an activated-ability delayed
# trigger (Killian's Confidence, Surge to Victory, Thunderblade Charge,
# Flitterwing Nuisance, Subira's second ability).
@pytest.mark.parametrize(
    "name",
    [
        "Feywild Visitor",
        "Popular Entertainer",
        "Dovin, Grand Arbiter",
        "Jace, Cunning Castaway",
        "Kaito Shizuki",
        "Vraska, Golgari Queen",
        "The Girl in the Fireplace",
        "Killian's Confidence",
        "Surge to Victory",
        "Thunderblade Charge",
        "Flitterwing Nuisance",
        "Subira, Tulzidi Caravanner",
    ],
)
def test_tribe_damage_trigger_nested_grant_and_delayed_arm(name):
    assert ("tribe_damage_trigger", "you", "") in _idents(name)


# ADR-0038 W3 batch 2 unit 6 — the _is_tribe_damage_source ANY-subtype
# widening (CR 510.1a: only a creature can deal combat damage, so a
# source filter naming a non-creature-core subtype like Vehicle is STILL
# a creature at the moment it connects — the population is animated/
# crewed). Edward Kenway / Setzer / The Thanos-Copter / The Omenkeel all
# watch "a Vehicle you control deals combat damage"; Adéwalé / Aphelia /
# Mistway Spy / Zurgo and Ojutai watch a tribal subtype (Assassin/Pirate/
# Gorgon/Dragon); Cosima's back face (The Omenkeel) is the DFC case.
@pytest.mark.parametrize(
    "name",
    [
        "Edward Kenway",
        "Setzer, Wandering Gambler",
        "The Thanos-Copter",
        "The Omenkeel",
        "Adéwalé, Breaker of Chains",
        "Aphelia, Viper Whisperer",
        "Mistway Spy",
        "Zurgo and Ojutai",
    ],
)
def test_tribe_damage_trigger_any_subtype_source_arm(name):
    assert ("tribe_damage_trigger", "you", "") in _idents(name)


def test_tribe_damage_trigger_or_recipient_arm():
    """The damage_recipient_is_player Or-recursion (CR 510.1c): "deals
    combat damage to a player or planeswalker/battle" reaches a player in
    the Player branch of the Or filter even though the OTHER branch is
    object-typed (Zagras / Hooded Blightfang / Vraska Swarm's Eminence /
    The Raven's Warning — beyond-legacy gains, legacy fires nothing
    tribe_damage_trigger-related for these; a genuine recall gain, not an
    over-fire)."""
    assert ("tribe_damage_trigger", "you", "") in _idents("Zagras, Thief of Heartbeats")
    assert ("tribe_damage_trigger", "you", "") in _idents("Hooded Blightfang")
    assert ("tribe_damage_trigger", "you", "") in _idents("Vraska, Swarm's Eminence")
    assert ("tribe_damage_trigger", "you", "") in _idents("The Raven's Warning")


def test_batched_combat_damage_mode_joins_the_event_read():
    """b10 follow-up (d): the ``DamageDoneOnceByController`` batched mode
    ("whenever one or more Rogues you control deal combat damage to a
    player" — Anowon) joins the shared deals_damage read — the combat
    connect, the ported to_opp lane, and the tribal population lane all
    fire (measured live parity)."""
    idents = _idents("Anowon, the Ruin Thief")
    assert ("combat_damage_matters", "opponents", "") in idents
    assert ("combat_damage_to_opp", "opponents", "") in idents
    assert ("tribe_damage_trigger", "you", "") in idents


def test_combat_damage_to_opp_excludes_planeswalker_only_recipient():
    """CR 102.1: a planeswalker is not a player. Zagras, Thief of Heartbeats's
    "Whenever a creature you control deals combat damage to a PLANESWALKER,
    destroy that planeswalker" satisfies ``combat_damage_matters`` (CR
    510.1b's player-OR-planeswalker read) but not this PLAYER-specific lane
    (CR 510.1c)."""
    idents = _idents("Zagras, Thief of Heartbeats")
    assert ("combat_damage_matters", "opponents", "") in idents
    assert "combat_damage_to_opp" not in {k for k, _s, _su in idents}


@pytest.mark.parametrize("name", ["Fire Giant's Fury", "Kang Dynasty"])
def test_combat_damage_unknown_mode_description_fallback(name):
    """ADR-0038 W3 batch 4: a GRANTED/DELAYED combat-damage trigger def whose
    ``mode`` phase leaves ``MirrorVariant(key="Unknown")`` entirely (Fire
    Giant's Fury's pump-attached delayed trigger "Whenever it deals combat
    damage to a player this turn, exile ..."; Kang Dynasty's Saga-granted
    watcher "whenever any of those creatures deals combat damage to a
    player, draw a card") — verified via direct node inspection
    (mode.key=="Unknown", damage_kind left the generic "Any"), so
    ``damage_to_player_trigger_kind`` bails on the event-tag check before it
    ever reaches the recipient. The node's OWN ``description`` field still
    carries the clause; :func:`_unknown_mode_combat_damage_to_player` reads
    it structurally (per-node, never a whole-card scan; CR 510.1b/c)."""
    idents = _idents(name)
    assert ("combat_damage_matters", "opponents", "") in idents
    assert ("combat_damage_to_opp", "opponents", "") in idents


@pytest.mark.parametrize(
    "name",
    [
        "Predators' Hour",  # AddKeyword-modification quote (menace + "Whenever
        # ~ deals combat damage to a player, exile ..." baked into the
        # description, no GrantTrigger node at all)
        "Sokrates, Athenian Teacher",  # activated-ability-granted
        # AddTargetReplacement quote ("if ~ would deal combat damage to a
        # player, prevent that damage. ...")
        "Steel Hellkite",  # passive "was dealt combat damage by ~ this
        # turn" reference inside an unrelated {X} activated ability's
        # target filter -- no trigger/replacement node names it at all
        "Trendy Circus Pirate",  # Unfinity Sticker Sheet TK-template: the
        # {TK} mana cost defeats phase's cost parser entirely, collapsing
        # the WHOLE triggered line to one opaque Unimplemented residue
    ],
)
def test_combat_damage_bare_quoted_grant_text_fallback(name):
    """ADR-0038 W3 batch 6: no typed trigger def (top-level/nested/delayed)
    reaches any of these -- :func:`~mtg_utils._card_ir.supplement.
    combat_damage_recipients_from_text` (reused verbatim, single-source from
    the OLD projection's own synthetic ``combat_damage`` trigger recovery)
    reads the FACE's own oracle as a last resort. CR 510.1b/510.1c/510.2."""
    idents = _idents(name)
    assert ("combat_damage_matters", "opponents", "") in idents
    assert ("combat_damage_to_opp", "opponents", "") in idents


@pytest.mark.parametrize("name", ["Kassandra, Eagle Bearer", "Spawning Kraken"])
def test_combat_damage_matters_top_level_unknown_mode_text_fallback(name):
    """ADR-0038 W3 batch 6: a TOP-LEVEL trigger unit whose ``mode`` phase
    leaves ``Unknown`` (Kassandra's Equipment-gated "Whenever a creature you
    control with a legendary Equipment attached to it deals combat damage to
    a player, draw a card"; Spawning Kraken's tribal "Whenever a Kraken,
    Leviathan, Octopus, or Serpent you control deals combat damage to a
    player, create ..." whose ``Unimplemented`` execute chain defeats the
    typed kind read) already fired ``combat_damage_to_opp`` via
    :func:`_unknown_mode_combat_damage_to_player` (that fallback was already
    wired into :func:`_combat_damage_to_opp_fires` for ANY node, including a
    bare top-level unit) but NOT ``combat_damage_matters`` -- the sibling
    lane's top-level ``emit(damage_to_player_trigger_kind(unit.node))`` call
    never tried the Unknown-mode fallback at all. Recovered via the SAME
    text-recovery fallback as the bare-quoted-grant class above (CR
    510.1b/510.1c)."""
    idents = _idents(name)
    assert ("combat_damage_matters", "opponents", "") in idents
    assert ("combat_damage_to_opp", "opponents", "") in idents


def test_combat_damage_matters_dfc_face_oracle_not_bulk_top_level():
    """ADR-0038 W3 batch 6: Optimus Prime's front-face DFC record carries no
    top-level ``oracle_text`` (blank/None at the bulk level) -- the delayed
    "When that creature deals combat damage to a player this turn, convert
    ~" clause is buried as a ``SequentialSibling`` Unimplemented sub-ability
    of the "Autobot Leader" back face's OWN attack trigger, readable only
    off THAT face's own ``tree.oracle`` (never the blank bulk field). CR
    510.1b/510.1c."""
    idents = _idents("Optimus Prime, Autobot Leader")
    assert ("combat_damage_matters", "opponents", "") in idents
    assert ("combat_damage_to_opp", "opponents", "") in idents


@pytest.mark.parametrize("name", ["Raphael, the Nightwatcher", "Blade Historian"])
def test_combat_damage_to_opp_double_strike_grant_low_confidence(name):
    """ADR-0038 W3 batch 6: a LOW-confidence heuristic -- "Attacking
    creatures you control have double strike" makes attackers connect with
    a player TWICE, a combat-damage-to-player payoff whose oracle never
    says "combat damage" at all (:data:`COMBAT_DAMAGE_TO_OPP_DS_GRANT_
    REGEX`, reused verbatim from the deleted legacy producer -- Raphael,
    Blade Historian, Berserkers' Onslaught, a disjoint corpus-bounded
    3-card class). ``combat_damage_matters`` does NOT fire for this class
    (legacy's own producer only ever adds ``combat_damage_to_opp``). CR
    510.1c."""
    idents = _idents(name)
    assert ("combat_damage_to_opp", "opponents", "") in idents
    assert "combat_damage_matters" not in {k for k, _s, _su in idents}


@pytest.mark.parametrize(
    ("name", "should_fire"),
    [
        ("Pestilence", True),  # DamageAll + player_filter All
        ("Earthquake", True),  # the X-form the deleted regex missed
        ("Witty Roastmaster", False),  # each-OPPONENT — one-sided (259 corpus)
        ("Pyroclasm", False),  # creatures-only sweep, no player reach
    ],
)
def test_symmetric_damage_each_player_filter_gate(name, should_fire):
    """CR 102.2/102.3: the each-PLAYER vs each-OPPONENT split is the whole
    gate, read off the effect's OWN player_filter node (checklist #5)."""
    assert (("symmetric_damage_each", "each", "") in _idents(name)) is should_fire


def test_aoe_ping_repeatable_gate():
    """CR 120.3: Pestilence's activated ``{B}`` DamageAll-creatures is a
    repeatable pinger; the one-shot Spell sweeps (Pyroclasm — mass_removal
    country; Earthquake — §9 only) never fire."""
    assert ("aoe_ping", "you", "") in _idents("Pestilence")
    assert "aoe_ping" not in _keys("Pyroclasm")
    assert "aoe_ping" not in _keys("Earthquake")


def test_creature_ping_power_scaled_gate():
    """CR 120.3: Ram Through's POWER-scaled Ref amount into a Creature-cored
    target fires; a fixed-amount pinger (Prodigal Sorcerer) never does."""
    assert ("creature_ping", "you", "") in _idents("Ram Through")
    assert "creature_ping" not in _keys("Prodigal Sorcerer")


@pytest.mark.parametrize("name", ["Abyssal Hunter", "Wave of Reckoning"])
def test_creature_ping_doer_widening_non_creature_recipient(name):
    """ADR-0038 W3 batch 4: creature_ping's real discriminator is the DOER,
    not the recipient — "a creature deals damage equal to ITS OWN power"
    fires regardless of who it reaches. Abyssal Hunter's recipient is a
    ``ParentTarget`` back-reference ("Tap target creature. This creature
    deals damage equal to its power to that creature"); Wave of Reckoning's
    is a self-fight ("Each creature deals damage to itself equal to its
    power" — CR 120.3). Neither is a structurally Creature-typed ``target``,
    so both need the widened doer read: the "to itself" text confirm
    (:data:`_POWER_SELF_RECIP`) or the amount's referent
    (:func:`crosswalk.deals_its_own_power`)."""
    assert ("creature_ping", "you", "") in _idents(name)


def test_creature_ping_adjudicated_gain_delirium():
    """ADJUDICATED GAIN over legacy: Delirium ("Tap target creature that
    player controls. That creature deals damage equal to its power to the
    player.") is a genuine CR 120.3 doer-based creature_ping member — a
    creature dealing damage equal to ITS OWN power, the exact shape legacy
    itself counts on Garruk Relentless / Alpha Brawl / Wisecrack (a doer
    creature reflexively burning a DIFFERENT recipient still counts).
    Legacy misses it only because its own empty-raw oracle fallback
    (``_CREATURE_PING_ORACLE``) is narrower than its raw-meaningful branch,
    and Delirium's per-effect raw happens to be empty in the OLD
    projection — a legacy fallback-regex gap, not a principled exclusion."""
    assert ("creature_ping", "you", "") in _idents("Delirium")


@pytest.mark.parametrize("name", ["Waltz of Rage", "Heartfire Hero"])
def test_creature_ping_damage_all_each_player_tag_widening(name):
    """ADR-0038 W3 batch 6: the anchor read only ``DealDamage``-tagged
    nodes; a "target creature you control deals damage equal to its power
    to each other creature" idiom (Waltz of Rage) types as ``DamageAll``
    (``damage_source='Target'`` -- the SOURCE dealing the damage is
    explicitly the earlier ``TargetOnly`` target), and a "when ~ dies, it
    deals damage equal to its power to each opponent" idiom (Heartfire
    Hero) types as ``DamageEachPlayer``. Both already decorate as the
    ``deal_damage`` CONCEPT (the crosswalk's tag->concept table maps all
    three DealDamage/DamageAll/DamageEachPlayer tags to it) but the lane's
    OWN per-node tag filter excluded anything but ``DealDamage``. CR 120.3.
    """
    assert ("creature_ping", "you", "") in _idents(name)


@pytest.mark.parametrize("name", ["Burning Anger", "Brawl"])
def test_creature_ping_nested_grant_deep_walk(name):
    """ADR-0038 W3 batch 6: a DealDamage/DamageAll node buried inside a
    GRANTED ability's OWN definition (an Aura's "Enchanted creature has
    '{T}: This creature deals damage equal to its power to any target.'" —
    Burning Anger; a static's "all creatures gain '{T}: This creature deals
    damage equal to its power to target creature.'" — Brawl) is reachable
    ONLY via a deep :func:`~mtg_utils._card_ir.crosswalk.iter_typed_nodes`
    walk — no unit's own ``effects`` tuple carries it (the granting
    static's own effect chain IS the grant modification, not the granted
    ability's inner effects). No per-node ``raw`` exists at this depth, so
    the doer-confirm reads the reminder-stripped whole-face oracle
    directly. CR 120.3."""
    assert ("creature_ping", "you", "") in _idents(name)


def test_creature_ping_parent_target_recipient_text_confirm():
    """ADR-0038 W3 batch 6: Lie in Wait ("Return target creature card from
    your graveyard to your hand. ~ deals damage equal to THAT CARD's power
    to target creature.") sources its power from a DIFFERENT object (the
    returned card, ``qty.scope=Demonstrative``) — the doer-confirm text
    patterns (:data:`_POWER_OWN_DOER` "its power", :data:`_POWER_SELF_
    RECIP` "to itself") never match "that card's power". The recipient IS
    structurally Creature-typed per CR 120.3, but phase's ``target`` field
    is a bare ``ParentTarget`` back-reference with no Filter to read —
    legacy's OWN structural read fires creature_ping off a Creature
    recipient ALONE, so :data:`_POWER_RECIP_CREATURE_TEXT`'s strict
    "power to target creature" anchor recovers it as a recipient-side text
    confirm (never a bare "to <n> creature" scan — see the constant's own
    over-fire-reverted docstring). CR 120.3."""
    assert ("creature_ping", "you", "") in _idents("Lie in Wait")


@pytest.mark.parametrize("name", ["Cut Propulsion", "Betrayal at the Vault"])
def test_creature_ping_multiply_and_empty_type_filters(name):
    """ADR-0038 W3 batch 6: Cut Propulsion's conditional "it deals TWICE
    THAT MUCH damage to itself instead" (flying branch) doubles an
    ``EventContextAmount`` anaphoric reference, not a bare ``Power`` ref —
    phase never separately models the un-doubled base clause, so the
    Multiply anchor widens to admit ``EventContextAmount`` too, gated
    behind the SAME :data:`_POWER_OWN_DOER` "power" text confirm (CR
    120.3). Betrayal at the Vault's DamageAll recipient
    ("each of two other target creatures") carries an EMPTY
    ``type_filters`` list (no Creature core type to read structurally) —
    it falls through to the SAME doer read every non-creature-typed
    recipient already uses (:func:`crosswalk.deals_its_own_power`: "Target
    creature you control deals damage equal to ITS POWER" — CR 120.3)."""
    assert ("creature_ping", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    ["Osseous Sticktwister", "Storm, Queen of Wakanda", "Lukka, Wayward Bonder"],
)
def test_creature_ping_adjudicated_gains_narrow_legacy_fallback(name):
    """ADJUDICATED GAINS over legacy (the SAME class as the already-ported
    Delirium precedent — a legacy fallback-regex gap, not a principled
    exclusion): Osseous Sticktwister's "... this creature deals damage
    equal to its power to each opponent who didn't sacrifice a permanent"
    never matches legacy's ``_CREATURE_PING_ORACLE`` (which requires a bare
    "to (another )?target" tail, not "to each opponent who..."); Storm,
    Queen of Wakanda's "Storm deals damage equal to HER power to that
    creature" uses a pronoun legacy's "deals damage equal to its power" regex
    never covers (only literal "its power"); Lukka's ultimate emblem
    ("Whenever a creature you control enters, it deals damage equal to its
    power to ANY TARGET") -- legacy's oracle-fallback regex's "to
    (?:another )?target" alt requires the bare word "target" immediately,
    never "any target". All three are genuine CR 120.3 doer-based
    creature_ping members (a creature/object dealing damage equal to its
    OWN power) the structural read now reaches; corpus-verified as this
    batch's only over-vs-legacy delta alongside Delirium."""
    assert ("creature_ping", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name", ["Batroc the Leaper", "Meglonoth", "Pandemonium", "Spider-Man 2099"]
)
def test_creature_ping_doer_read_off_the_amounts_referent(name):
    """A doer dealing damage equal to its own power, read off the amount's
    referent rather than the words "deals damage equal to its power":
    Batroc's "his power", Meglonoth's "this creature's power",
    Pandemonium's "have it deal damage equal to its power", Spider-Man 2099's
    "his power" — each the object that deals the damage."""
    assert ("creature_ping", "you", "") in _idents(name)


@pytest.mark.parametrize("name", ["Bind the Monster", "Form of the Dinosaur"])
def test_creature_ping_doer_power_dealt_to_you_is_no_ping(name):
    """A creature dealing its own power to you is a drawback, not a ping: Bind
    the Monster's enchanted creature ("It deals damage to you equal to its
    power") and the creature Form of the Dinosaur fights ("that creature deals
    damage equal to its power to you")."""
    assert "creature_ping" not in _keys(name)


def _power_sites(name: str) -> list[tuple[AbilityUnit, object, object]]:
    """Every (unit, effect node, Power quantity) of *name*'s damage effects."""
    out = []
    for unit in _tree(name).units:
        for c in unit.effects:
            amount = getattr(c.node, "amount", None)
            if tag_of(amount) == "Multiply":
                amount = getattr(amount, "inner", None)
            qty = getattr(amount, "qty", None) if tag_of(amount) == "Ref" else None
            if tag_of(qty) == "Power":
                out.append((unit, c.node, qty))
    return out


@pytest.mark.parametrize(
    ("name", "kind", "own_doer"),
    [
        ("Abyssal Hunter", "self", True),
        ("Chandra's Ignition", "target", True),
        ("Nibelheim Aflame", "target", True),
        ("Delirium", "target", True),
        ("Rupture", "that", False),
        ("Fling", "cost", False),
        ("Warstorm Surge", "event", True),
        ("Moonlight Hunt", "batch", True),
    ],
)
def test_quantity_referent_names_the_object_a_size_reads_off(name, kind, own_doer):
    """The object a power-scaled amount reads off (:func:`quantity_referent`):
    the card itself (Abyssal Hunter's own power), a target of an earlier effect
    (Chandra's Ignition's "Target creature you control", Nibelheim Aflame's and
    Delirium's "it"), the creature an earlier effect sacrificed (Rupture's "that
    creature's power"), a cost's (Fling), the triggering object (Warstorm
    Surge), each source of a batch (Moonlight Hunt) — and whether it is the
    damage's own dealer (:func:`deals_its_own_power`)."""
    sites = _power_sites(name)
    assert sites
    unit, node, qty = sites[0]
    assert quantity_referent(qty, unit, holder=node).kind == kind
    assert deals_its_own_power(node, unit) is own_doer


def test_quantity_referent_resolves_the_effect_it_names():
    """The referent of a ``Target`` / ``Demonstrative`` size is the earlier
    effect that names the object: Chandra's Ignition's own-creature target
    (CR 115.1), Rupture's sacrifice (CR 701.21a)."""
    unit, node, qty = _power_sites("Chandra's Ignition")[0]
    ref = quantity_referent(qty, unit, holder=node)
    assert ref.effect is not None
    assert ref.effect.node is not node
    assert tag_of(getattr(ref.effect.node, "target", None)) == "Typed"
    unit, node, qty = _power_sites("Rupture")[0]
    ref = quantity_referent(qty, unit, holder=node)
    assert ref.effect is not None
    assert ref.effect.concept == "sacrifice"


# ── Batch 11: counter / ETB / cast trigger-event cluster (§C) ────────────────


def test_counter_place_trigger_typed_lore_gate():
    """CR 122.1 + 715.2b: Scurry Oak's P1P1 CounterAdded payoff fires; a
    Saga's chapters ARE lore-CounterAdded triggers ("{rN}—[Effect]" means
    "When one or more lore counters are put onto this Saga…") — History of
    Benalia's three lore-typed chapters must not open a counters
    build-around. The typed counter_filter is a CLEANER gate than live's
    type_line sniff."""
    assert ("counter_place_trigger", "you", "") in _idents("Scurry Oak")
    assert "counter_place_trigger" not in _keys("History of Benalia")


def test_counter_place_trigger_effect_and_opponent_vetoes():
    """Cathars' Crusade PLACES counters via effect (ChangesZone trigger +
    PutCounterAll — no CounterAdded mode) and stays out. The placer rides
    ``valid_target``: Bold Plagiarist watches an OPPONENT put counters and is
    vetoed (checklist #6), while Kros and Generous Patron watch YOU put
    counters on a creature you don't control — Generous Patron's ruling: it
    triggers "when you put counters on a creature you don't control" — a
    payoff of your own placement (CR 122.6)."""
    assert "counter_place_trigger" not in _keys("Cathars' Crusade")
    assert "counter_place_trigger" not in _keys("Bold Plagiarist")
    assert ("counter_place_trigger", "you", "") in _idents("Kros, Defense Contractor")
    assert ("counter_place_trigger", "you", "") in _idents("Generous Patron")


@pytest.mark.parametrize("name", ["Cursed Wombat", "Danny Pink"])
def test_counter_place_trigger_reads_a_granted_trigger(name):
    """ "Permanents / Creatures you control have 'Whenever one or more counters
    are put on this …'": the payoff is a GrantTrigger, read through
    ``iter_nested_trigger_defs``."""
    assert ("counter_place_trigger", "you", "") in _idents(name)


def test_counter_place_trigger_skips_a_self_countdown():
    """Midnight Clock's "When the twelfth hour counter is put on this
    artifact" is a countdown the card feeds itself — the Saga-chapter shape
    (CR 715.2b) — not a payoff for the deck's counter placement."""
    assert "counter_place_trigger" not in _keys("Midnight Clock")


def test_tribal_etb_multi_vocab_gate():
    """CR 603.6a: Noxious Ghoul's Or[SelfRef, Zombie] watcher surfaces the
    vocab-validated Zombie subtype through the Or walk; Soul Warden's
    generic Creature watcher is creature_etb, not tribal."""
    assert ("tribal_etb_multi", "you", "") in _idents("Noxious Ghoul")
    assert "tribal_etb_multi" not in _keys("Soul Warden")


def test_typed_enters_punish_damage_direction():
    """CR 603.6a + 102.2/102.3: Witty Roastmaster's your-creature ETB +
    typed ``DamageEachPlayer {player_filter: Opponent}`` fires (the shape
    live could only recover from raw); Suture Priest (opponent-enterer
    watcher / GainLife payoff) and Soul Warden (no damage) never do."""
    assert ("typed_enters_punish", "you", "") in _idents("Witty Roastmaster")
    assert "typed_enters_punish" not in _keys("Suture Priest")
    assert "typed_enters_punish" not in _keys("Soul Warden")


def test_noncreature_cast_punish_non_entry_gate():
    """CR 603.2 + 102.2 (scope "any" — "a player" includes you): Ruric
    Thar's ``{Non: Creature}`` watched-spell entry is the discriminator,
    read via the negation-aware non-type read; Beast Whisperer (Creature
    core) stays out."""
    assert ("noncreature_cast_punish", "any", "") in _idents("Ruric Thar, the Unbowed")
    assert "noncreature_cast_punish" not in _keys("Beast Whisperer")


def test_noncreature_cast_punish_prowess_caster_gate():
    """Checklist #5 (corpus-measured — 126 prowess over-fires without it):
    the YOU-cast noncreature REWARD (Burning Prophet — ``valid_target
    {Controller}``) is prowess, not a punisher, and never fires; Ruric
    Thar's recipient-less symmetric watcher still does."""
    assert "noncreature_cast_punish" not in _keys("Burning Prophet")


# ── Batch 11: tap cluster (§D) ───────────────────────────────────────────────


def test_tap_down_opponent_and_detain_arms():
    """CR 701.26a + 701.35 (Detain glossary: "temporarily stops a permanent
    from attacking, blocking, or having its activated abilities
    activated"): Dungeon Geists' opponent-controlled tap target fires arm
    a; Azorius Arrester's Detain fires arm b; the controller-null taps
    (Master Decoy, Frost Titan) are tapper_engine only — live's strict opp
    gate."""
    assert ("tap_down", "opponents", "") in _idents("Dungeon Geists")
    assert ("tap_down", "opponents", "") in _idents("Azorius Arrester")
    assert "tap_down" not in _keys("Master Decoy")
    assert "tap_down" not in _keys("Frost Titan")


def test_tapper_engine_real_target_and_cost_self_exclusion():
    """CR 701.26a: Master Decoy / Frost Titan's SetTapState with a real
    Typed target fire scope "any" (Frost Titan also via the typed CantUntap
    static rider); Prodigal Sorcerer's tap-as-COST emits no SetTapState
    effect and self-excludes (live's subject-is-not-None gate)."""
    assert ("tapper_engine", "any", "") in _idents("Master Decoy")
    assert ("tapper_engine", "any", "") in _idents("Frost Titan")
    assert ("tapper_engine", "any", "") in _idents("Dungeon Geists")
    assert "tapper_engine" not in _keys("Prodigal Sorcerer")


def test_tap_untap_matters_trigger_events():
    """CR 603.2e + 701.26a: the becomes-tapped payoff (Attentive Sunscribe —
    Taps mode) and the Inspired becomes-untapped payoff (Pain Seer — Untaps
    mode, SelfRef live-included) fire; the tap DOER (Master Decoy) never
    does."""
    assert ("tap_untap_matters", "you", "") in _idents("Attentive Sunscribe")
    assert ("tap_untap_matters", "you", "") in _idents("Pain Seer")
    assert "tap_untap_matters" not in _keys("Master Decoy")


# ── Batch 11: library / zone cluster (§E) ────────────────────────────────────


def test_dig_until_own_library_gate():
    """CR 701.20a: Hermit Druid's RevealUntil with player {Controller}
    fires; the FIXED-count reveal (Fact or Fiction — a RevealTop node, a
    different node type) never does."""
    assert ("dig_until", "you", "") in _idents("Hermit Druid")
    assert "dig_until" not in _keys("Fact or Fiction")


def test_dig_until_excludes_their_library_mis_stamps():
    """Phase stamps ``player: Controller`` on "EACH OPPONENT reveals cards
    from the top of THEIR library" (Mind Grind — the [P17]/[P28]
    Controller mis-stamp family on RevealUntil), so the digger gate alone
    passes on opponent-mill cards live excludes. The [P8]/[P21]-precedent
    "their library" description screen restores the boundary; all 69
    both-members are "your library" digs (parity-verified), pinned by the
    Hermit Druid positive above."""
    assert "dig_until" not in _keys("Mind Grind")


def test_dig_until_exile_from_top_until_tag():
    """CR 701.13 + 701.20a: ``ExileFromTopUntil`` is phase's EXILE-side
    sibling of ``RevealUntil`` — the same dig-until-a-condition shape,
    just to Exile instead of staying revealed (Demonlord Belzenlok: "exile
    cards from the top of your library until you exile a nonland card").
    The TAG_MAP maps it to the SAME ``reveal_until`` concept as RevealUntil
    (ADR-0037/0038 W3), so the lane's structural arm covers it with no
    special-case (:func:`reveal_until_player` reads ``.player`` generically
    off either tag)."""
    assert ("dig_until", "you", "") in _idents("Demonlord Belzenlok")


def test_dig_until_nested_grant_descent():
    """A GRANTED trigger (Time Lord Regeneration's "gains ... 'When this
    creature dies, reveal cards from the top of your library until you
    reveal a Time Lord creature card...'") carries its own RevealUntil
    execute effect that is never its own top-level concept node — the
    connive_makers / opponent_cast_matters shared descent
    (``iter_nested_trigger_defs``) reaches it (ADR-0037/0038 W3). CR
    701.20a."""
    assert ("dig_until", "you", "") in _idents("Time Lord Regeneration")


def test_dig_until_unimplemented_grammar_recovery():
    """Mass Polymorph's "reveal cards from the top of your library until
    you reveal that many creature cards" is a genuine Unimplemented
    residue (phase's own reveal-until parser doesn't structure a
    COUNT-tracked "that many" stop condition) — the shared clause
    grammar's ``dig_until`` token re-decorates it to the real
    ``reveal_until`` concept (ADR-0038 / ADR-0037/0038 W3), which the lane
    trusts unconditionally via ``ConceptNode.recovered_by`` (the grammar's
    "your library" ... "until" gate already establishes the digger is
    YOU). CR 701.20a."""
    assert ("dig_until", "you", "") in _idents("Mass Polymorph")


def test_dig_until_no_residue_multi_card_fallback():
    """Invasion of Alara's ETB "exile cards from the top of your library
    until you exile TWO nonland cards with mana value 4 or less" defeats
    phase's own ExileFromTopUntil DynamicQty parser — it degrades to a
    bare single-card ``ChangeZone`` with NO Unimplemented node surviving
    to re-decorate (a genuine ADR-0038-amendment "no residue" class 2
    gap). The whole-card oracle-text fallback
    (``_DIG_UNTIL_NO_RESIDUE_RE``) recovers it structurally (ADR-0037/0038
    W3). CR 701.13/701.20a."""
    assert ("dig_until", "you", "") in _idents("Invasion of Alara")


def test_exile_until_leaves_duration_gate():
    """CR 611.2b + 603.6c: both O-Ring forms carry ``UntilHostLeavesPlay``
    on the exiling unit (Banisher Priest single-trigger; Oblivion Ring's
    ETB trigger — the return half alone never fires per CR 603.6c's
    from-anywhere caveat); a bare exile removal (Path to Exile — no
    duration) is the ported exile_removal, not this lane. Case law
    (Banisher Priest): a token exiled this way ceases to exist."""
    assert ("exile_until_leaves", "you", "") in _idents("Banisher Priest")
    assert ("exile_until_leaves", "you", "") in _idents("Oblivion Ring")
    assert "exile_until_leaves" not in _keys("Path to Exile")


# ── Batch 11: bonus ports (§F) ───────────────────────────────────────────────


def test_typed_spellcast_you_cast_discriminator():
    """CR 603.2 + 102.2: the typed you-cast discriminator — Lys Alana's
    "Whenever you cast an Elf spell" carries ``valid_target {Controller}``
    and fires subject Elf (REPLACES live's "you cast" oracle-regex gate);
    the symmetric hoser (Elvish Handservant — no valid_target) and the
    subtype-less creature-cast watcher (Beast Whisperer) never fire."""
    assert ("typed_spellcast", "you", "Elf") in _idents("Lys Alana Huntmaster")
    assert "typed_spellcast" not in _keys("Elvish Handservant")
    assert "typed_spellcast" not in _keys("Beast Whisperer")


# ADR-0038 W3 batch 2 unit 2 — the typed_spellcast CastWithKeyword arm (CR
# 601.3e's cast-keyword grant is a cast payoff same as a cost discount):
# top-level (Ezio's Freerunning, Hunting Velociraptor's Prowl, The First
# Sliver's Cascade, and the "you may cast X spells as though they had
# flash" family) and the SAME arm reads BOTH tree positions via
# iter_nested_spellcast_static_modes -- a GrantStaticAbility.definition
# nesting (Acolyte of Bahamut) and a created token's own static_abilities
# nesting (The Eleventh Hour).
@pytest.mark.parametrize(
    ("name", "subject"),
    [
        ("Ezio Auditore da Firenze", "Assassin"),
        ("Hunting Velociraptor", "Dinosaur"),
        ("The First Sliver", "Sliver"),
        ("Ashling, the Limitless", "Elemental"),
        ("Blur of Heroism", "Hero"),
        ("Breath of the Sleepless", "Spirit"),
        ("Mai and Zuko", "Ally"),
        ("Rattlechains", "Spirit"),
        ("Renari, Merchant of Marvels", "Dragon"),
        ("Singer of Swift Rivers", "Merfolk"),
        ("Whirlwing Stormbrood", "Dragon"),
    ],
)
def test_typed_spellcast_cast_with_keyword_arm(name, subject):
    assert ("typed_spellcast", "you", subject) in _idents(name)


def test_typed_spellcast_nested_grant_descent():
    """The GrantStaticAbility.definition nesting (Acolyte of Bahamut's
    "Commander creatures you own have '... Dragon spell ... costs {2}
    less ...'") and the created-token static_abilities nesting (The
    Eleventh Hour's Human token granting "Doctor spells you cast cost {1}
    less") both fire via the SAME deep-walk arm as the top-level static
    form. CR 601.2f."""
    assert ("typed_spellcast", "you", "Dragon") in _idents("Acolyte of Bahamut")
    assert ("typed_spellcast", "you", "Doctor") in _idents("The Eleventh Hour")


def test_typed_spellcast_reduce_next_spell_cost_arm():
    """Invasion of the Giants' Saga chapter III ("The next Giant spell you
    cast this turn costs {2} less to cast") is a ONE-SHOT
    ``ReduceNextSpellCost`` effect, a distinct typed node from the
    persistent ``ModifyCost`` static. CR 601.2f / 715."""
    assert ("typed_spellcast", "you", "Giant") in _idents("Invasion of the Giants")


def test_typed_spellcast_replicate_grant_text_idiom():
    """ "Each <Subtype> spell you cast has replicate" (Hatchery Sliver, Ian
    Chesterton's "Each Saga spell you cast has replicate") phase's static
    parser cannot express -- a last-resort text idiom over the Unimplemented
    residue's own parse-failure description, corpus-verified singleton per
    subject (the third corpus hit, Djinn Illuminatus's "sorcery", is not a
    creature-subtype vocab word and silently drops). CR 601.2f / 702."""
    assert ("typed_spellcast", "you", "Sliver") in _idents("Hatchery Sliver")
    assert ("typed_spellcast", "you", "Saga") in _idents("Ian Chesterton")


def test_typed_spellcast_alt_cost_text_idiom():
    """Kentaro, the Smiling Cat's "You may pay {X} rather than pay the mana
    cost for Samurai spells you cast" is an alternative-cost PayCost effect
    with NO subject field at all (phase drops "for Samurai spells you cast"
    entirely) -- last-resort whole-card text idiom, corpus-verified
    singleton (the only "for <word> spells you cast" hit across the whole
    commander-legal bulk corpus that resolves to a real creature-subtype
    vocab word). CR 601.2f."""
    assert ("typed_spellcast", "you", "Samurai") in _idents("Kentaro, the Smiling Cat")


# ADR-0038 W3 batch 2 unit 2 — beyond-legacy gains: the SECOND subtype in an
# "X spells and Y spells you cast cost {N} less" list (the legacy regex's
# `\b([A-Za-z]+?)s? spells? you cast\b` pattern only anchors on the word
# IMMEDIATELY preceding "you cast" -- an incidental verb-adjacency gap, not
# a deliberate single-subtype policy: `filter_subtypes` already recurses
# Or/And filters and reads every subtype), and the full "outlaw" group
# (Assassin/Mercenary/Pirate/Rogue/Warlock, CR 702.136) a valid_card/
# affected AnyOf filter decomposes into per-subtype signals.
@pytest.mark.parametrize(
    ("name", "subjects"),
    [
        ("Ballyrush Banneret", {"Kithkin", "Soldier"}),
        ("Bosk Banneret", {"Treefolk", "Shaman"}),
        ("Brighthearth Banneret", {"Elemental", "Warrior"}),
        ("Frogtosser Banneret", {"Goblin", "Rogue"}),
        ("Stonybrook Banneret", {"Merfolk", "Wizard"}),
        ("Herald of War", {"Angel", "Human"}),
        (
            "The Destined Warrior",
            {"Cleric", "Rogue", "Warrior", "Wizard"},
        ),
        (
            "Discreet Retreat",
            {"Assassin", "Mercenary", "Pirate", "Rogue", "Warlock"},
        ),
        (
            "Double Down",
            {"Assassin", "Mercenary", "Pirate", "Rogue", "Warlock"},
        ),
    ],
)
def test_typed_spellcast_multi_subtype_beyond_legacy_gain(name, subjects):
    got = {s for k, _sc, s in _idents(name) if k == "typed_spellcast"}
    assert subjects <= got


def test_typed_spellcast_eldrazi_trigger_gain():
    """Emrakul's Influence's "Whenever you cast an Eldrazi creature spell
    with mana value 7 or greater, draw two cards" fires via the pre-existing
    cast_spell trigger arm -- a genuine beyond-legacy recall gain (CR
    109.3 / 601.2 / 603.2)."""
    assert ("typed_spellcast", "you", "Eldrazi") in _idents("Emrakul's Influence")


def test_legends_matter_filter_property():
    """CR 205.4d: Reki's ``HasSupertype: Legendary`` watched-spell filter
    fires; being legendary ITSELF (Ruric Thar — no Legendary-referencing
    filter) is not legends-matter."""
    assert ("legends_matter", "you", "") in _idents("Reki, the History of Kamigawa")
    assert "legends_matter" not in _keys("Ruric Thar, the Unbowed")


def test_historic_matters_filter_property():
    """CR 700.6 ("The term historic refers to an object that has the
    legendary supertype, the artifact card type, or the Saga subtype"):
    Jhoira's ``Historic`` filter property fires; Reki's Legendary-only
    filter does not cross-fire."""
    assert ("historic_matters", "you", "") in _idents("Jhoira, Weatherlight Captain")
    assert "historic_matters" not in _keys("Reki, the History of Kamigawa")


@pytest.mark.parametrize(
    "name",
    [
        "Curator's Ward",  # LeavesBattlefield "if it was historic" condition
        "Sanctum Spirit",  # activation cost "Discard a historic card"
        "Jhoira's Familiar",  # ModifyCost affected drops the Historic filter
        "Banish to Another Universe",  # Affinity for historic permanents
        "The Eighth Doctor",  # multi-clause Unimplemented, no Historic node
        "Havi, the All-Father",  # Unrecognized static condition, raw text only
    ],
)
def test_historic_matters_bare_word_bridge_synthesis(name):
    """ADR-0037/0038 synthesis: CR 700.10 defines historic (artifact,
    legendary, Saga), but phase drops the qualifier ENTIRELY for these six
    shapes — no typed Historic filter property survives anywhere in the
    tree, only the bare word in the whole-card oracle.
    ``tree_synthesis._arm_historic_matters`` mirrors the OLD-IR
    ``_recover_historic_subject``/``_HISTORIC_REF`` bare-word fallback
    byte-for-byte."""
    assert ("historic_matters", "you", "") in _idents(name)


def test_self_blink_chain_join():
    """CR 611.2b (contrast 603.6c): Aetherling's ChangeZone SelfRef→Exile +
    the delayed ParentTarget return in the SAME unit fires (live is
    kept-mirror-ONLY — STALE for the v0.9.0 mirror); exiling ANOTHER target
    (Banisher Priest, Oblivion Ring) fails the SelfRef gate."""
    assert ("self_blink", "you", "") in _idents("Aetherling")
    assert "self_blink" not in _keys("Banisher Priest")
    assert "self_blink" not in _keys("Oblivion Ring")


def test_self_blink_is_no_transform_and_no_unearth():
    """The self-blink key is the ``labels.blinks_itself`` view (ADR-0070, "the
    blink lanes become labels"): a return as another face is no blink, the
    transforming-Saga chapter flip ("Exile this Saga, then return it to the
    battlefield transformed" — The Restoration of Eiganjo) and a non-Saga
    transform flip (Liliana, Heretical Healer's) alike (the coordinator's G122
    (1)); unearth's graveyard-origin return (Anathemancer — CR 702.84a) takes
    no permanent off the battlefield."""
    assert "self_blink" not in _keys("The Restoration of Eiganjo")
    assert "self_blink" not in _keys("Anathemancer")
    assert "self_blink" not in _keys("Liliana, Heretical Healer")


# ── Batch 11: batch-10 adjudicated follow-ups ────────────────────────────────


def test_ltb_matters_condition_arm_zone_precise():
    """Follow-up (a): the Revolt-family typed ``ZoneChangeCountThisTurn
    {from: Battlefield}`` condition with controller You fires (Airdrop
    Aeronauts); Morbid's ``to: Graveyard`` variant (Tragic Slip — a death
    check) is zone-precise and never fires."""
    assert ("ltb_matters", "you", "") in _idents("Airdrop Aeronauts")
    assert "ltb_matters" not in _keys("Tragic Slip")


def test_creature_etb_entered_this_turn_arm():
    """Follow-up (b): the "you had a creature enter under your control this
    turn" condition family carries a typed ``EnteredThisTurn`` qty whose
    filter is Creature-cored + controller You (Bellowing Elk); the
    Celebration nonland-permanent form (Ash, Party Crasher) fails the
    Creature gate (measured live parity)."""
    assert ("creature_etb", "you", "") in _idents("Bellowing Elk")
    assert "creature_etb" not in _keys("Ash, Party Crasher")


# ── ADR-0038 W3 batch 6 (draw-etb-tokens cluster): creature_etb PROMOTED ────


def test_creature_etb_nested_grant_descent():
    """Arm 4: a ``CreateEmblem``/``GrantTrigger`` nested creature-ETB def
    fires via :func:`is_creature_etb_trigger_def` applied to
    :func:`iter_nested_trigger_defs`'s yield — Kiora, Master of the Depths's
    -8 emblem ("Whenever a creature you control enters, you may have it
    fight target creature") and Nurturing Presence's Aura grant (Enchanted
    creature has "Whenever a creature you control enters, ~ gets +1/+1
    ..."). CR 603.6a."""
    assert ("creature_etb", "you", "") in _idents("Kiora, Master of the Depths")
    assert ("creature_etb", "you", "") in _idents("Nurturing Presence")


def test_creature_etb_delayed_trigger_descent():
    """Arm 5: a ``CreateDelayedTrigger``'s ``WheneverEvent`` watcher fires
    via :func:`iter_delayed_trigger_condition_defs` — First Day of Class
    (an Instant installing a temporary "whenever a creature you control
    enters this turn" watcher, not itself a top-level trigger unit).
    CR 603.6a / 603.2."""
    assert ("creature_etb", "you", "") in _idents("First Day of Class")


def test_creature_etb_entersorattacks_widening():
    """The compound ``entersorattacks`` event (Kindred Discovery's
    "Whenever a creature you control of the chosen type enters or attacks,
    draw a card") folds into :func:`is_creature_etb_trigger_def` — CR 603.2
    (one trigger condition naming two alternative events; the predicate
    only asserts the entering half applies)."""
    assert ("creature_etb", "you", "") in _idents("Kindred Discovery")


def test_creature_etb_unknown_mode_description_fallback():
    """Arm 6: :func:`_unknown_mode_creature_etb` reads an Unknown-mode
    trigger's OWN ``description`` when phase's typed ``valid_card`` parse
    can't represent the filter — Symmetry Matrix's "power equal to its
    toughness" filter defeats structural parse and falls back to
    ``mode.key == "Unknown"``. CR 603.6a."""
    assert ("creature_etb", "you", "") in _idents("Symmetry Matrix")


def test_creature_etb_unimplemented_ability_fallback():
    """Arm 7: :func:`_unimplemented_ability_creature_etb` reads a WHOLE-
    ability Unimplemented node's own description — the Stickers family's
    ``{TK}``-templated line (Familiar Beeble Mascot: "Whenever a creature
    enters under your control, creatures you control get +1/+1 until end
    of turn"). Full-corpus re-measure: exactly 3 Stickers cards fire,
    nothing else. CR 603.6a."""
    assert ("creature_etb", "you", "") in _idents("Familiar Beeble Mascot")


def test_creature_etb_soulbond_graft_gain():
    """cw_only gain (pre-existing top-level Arm 1, verified this batch): CR
    702.95a's Soulbond and CR 702.58a's Graft each parse as TWO trigger
    units — the SelfRef "when this creature enters, pair/graft" half
    (excluded, ETB value on itself) and a "whenever ANOTHER creature you
    control enters" half with a Creature-typed ``valid_card`` that fires
    normally (Silverblade Paladin, Cytoplast Root-Kin)."""
    assert ("creature_etb", "you", "") in _idents("Silverblade Paladin")
    assert ("creature_etb", "you", "") in _idents("Cytoplast Root-Kin")


def test_creature_etb_shed_cast_trigger_counter_modifier():
    """Adjudicated SHED (class 1): "whenever you cast a creature spell,
    that creature enters with N additional counters" (Boreal Outrider) is a
    CAST-triggered replacement of how the permanent enters (CR 614.12), not
    an ENTERS-event trigger — ``creature_cast_trigger``'s own docstring
    already names this card as ITS gap, confirming the lane boundary."""
    assert "creature_etb" not in _keys("Boreal Outrider")


def test_creature_etb_shed_combat_damage_recency_condition():
    """Adjudicated SHED (class 2): a combat-damage trigger merely
    CONDITIONED on "that creature entered this turn" (Samut, Vizier of
    Naktamun) is watching combat damage (CR 510.1b), not entering — the
    recency check is a condition on an unrelated trigger, not an ETB
    payoff."""
    assert "creature_etb" not in _keys("Samut, Vizier of Naktamun")


def test_creature_etb_shed_cross_clause_regex_bleed():
    """Adjudicated SHED (class 3): legacy's whole-card regex mirror spans
    an unrelated "a"/"creature"/"enter[s]" across a newline-joined,
    period-less span of UNRELATED ability lines (Kitnap's Gift reminder
    "a card" + "Enchant creature" + "this Aura enters" bleeding together)
    — never a real creature-ETB trigger. The per-node description arms
    (Arms 6/7) don't reproduce this because each node's description is
    scoped to ONE ability, never blended with a sibling's text."""
    assert "creature_etb" not in _keys("Kitnap")


def test_creature_etb_shed_noncreature_doubler():
    """Adjudicated SHED (class 4): the ``DOUBLER`` regex fires on a
    LAND-entering trigger doubler with no Creature filter at all (Traveling
    Chocobo: "If a land or Bird you control entering ... triggers an
    additional time") — CR 603.6a requires the watched event's filter
    include the Creature core type; Arm 2's structural
    ``double_triggers_cause_core_types`` gate correctly excludes it."""
    assert "creature_etb" not in _keys("Traveling Chocobo")


def test_creature_etb_shed_selfref_own_targeting_filter():
    """Adjudicated SHED (class 5): Sweet-Gum Recluse's SelfRef "When this
    creature enters, put counters on ... target creatures that entered this
    turn" — the ONLY "creature ... enter" match is its OWN targeting
    restriction, not a payoff engine watching OTHER creatures enter;
    consistent with the SelfRef-exclusion design (Elvish Visionary)."""
    assert "creature_etb" not in _keys("Sweet-Gum Recluse")


# invariant: the text read behind it went, the signal stays
def test_creature_etb_asks_what_entered_last_turn():
    """Ephara, God of the Polis's "if you had another creature enter the
    battlefield under your control last turn, draw a card" is no enters event:
    its condition counts what entered, read by our own parser with the turn it
    looks at, and stands on the same arm as "this turn"."""
    read = _idents_as_typed("Ephara, God of the Polis", lambda _rec: None)
    assert ("creature_etb", "you", "") in read


def test_damage_prevention_shield_replacement_arm():
    """Follow-up (c): the CR 615 prevention-shield MEMBERSHIP via typed
    ``shield_kind {Prevention}`` on a DamageDone replacement (Palisade
    Giant family) — redirect SEMANTICS deliberately uncaptured
    (damage_redirect stays KEPT); an amplify replacement with no shield
    (Furnace of Rath) never fires this lane."""
    assert ("damage_prevention", "you", "") in _idents("Palisade Giant")
    assert "damage_prevention" not in _keys("Furnace of Rath")


def test_damage_prevention_shield_excludes_offensive_curse():
    """Treacherous Link ("All damage that would be dealt to enchanted
    creature is dealt to its controller instead") is an OFFENSIVE curse —
    phase emits a bare shield_kind{Prevention} structurally identical to
    Pariah ([P29]). The description screen keys on the SHIELDED subject:
    "dealt to enchanted creature is dealt to" → veto; Pariah ("dealt to
    YOU is dealt to enchanted creature instead") and Mirror Strike
    ("dealt to YOU ... dealt to its controller instead") protect you —
    Pariah keeps firing, Mirror Strike's non-fire is pinned (adjudicated
    corpus scan: exactly two redirect-to-controller shields exist)."""
    assert "damage_prevention" not in _keys("Treacherous Link")
    assert ("damage_prevention", "you", "") in _idents("Pariah")


@pytest.mark.parametrize(
    "name",
    [
        # phase v0.94.0 fails these static CR 615.1a prevention lines it
        # structured through v0.86.0 as Prevention replacements; the ledger
        # rows damage_prevention_replacement_parse_failure (the four
        # replacement_structure residues + Silhouette's unparsed_replacement)
        # and gated_prevention_parked (Camel's line, an as_long_as_gate
        # residue since v0.118.0, a hollow static before) keep
        # them served until phase restores the structure. The MEMBERSHIP pin:
        # test_bridge_ledger pins the rows' mechanism, and when they graduate
        # that goes while this stays (the graduation rule).
        "Light of Sanction",
        "Well-Laid Plans",
        "Ironscale Hydra",
        "Hyperion, Supreme Hero",
        "Silhouette",
        "Camel",
    ],
)
def test_damage_prevention_v094_parse_failures_stay_served(name):
    assert ("damage_prevention", "you", "") in _idents(name)


@pytest.mark.parametrize("name", ["Phyrexian Vindicator", "Stuffy Doll Avatar"])
def test_damage_prevention_bridge_skips_prevent_and_reflect(name):
    """The near miss: the same failed-replacement residue on a prevent-and-
    reflect card ("When damage is prevented this way, …") — never a
    damage_prevention member (Vindicator is damage_redirect's), so the bridge
    stays out."""
    assert "damage_prevention" not in _keys(name)


def test_opponent_cast_matters_spell_cast_or_copy_mode():
    """Follow-up (e): the batched ``SpellCastOrCopy`` mode joins the read —
    Mage Hunter's opponent-scoped valid_target fires; the Controller-scoped
    Magecraft form (Archmage Emeritus) stays out on the same recipient
    gate."""
    assert ("opponent_cast_matters", "opponents", "") in _idents("Mage Hunter")
    assert "opponent_cast_matters" not in _keys("Archmage Emeritus")


def test_base_pt_set_dynamic_pair_arm():
    """Follow-up (f): the DYNAMIC base-P/T-set pair ``SetPowerDynamic`` +
    ``SetToughnessDynamic`` fires on both shapes — the one-shot nested
    static ("base power and toughness X/X" — Biomass Mutation) and the
    top-level equipped-creature static (Aettir and Priwen). Distinct from
    the SetDynamicPower CDA tags (variable_pt — Tarmogoyf's */*)."""
    assert ("base_pt_set", "any", "") in _idents("Biomass Mutation")
    assert ("base_pt_set", "any", "") in _idents("Aettir and Priwen")


# ── Batch 12: §A trigger-event payoff cluster ────────────────────────────────


def test_scry_surveil_matters_trigger_not_effect():
    """CR 701.22a / 701.25a: a Scry/Surveil TRIGGER mode is the payoff
    (Arwen Undómiel's "whenever you scry", Whispering Snitch / Mirko's
    surveil watchers); a bare Scry EFFECT node (Opt — a doer, gate #4
    membership) never fires — doers ride the ported topdeck_selection."""
    for name in ("Arwen Undómiel", "Whispering Snitch", "Mirko, Obsessive Theorist"):
        assert ("scry_surveil_matters", "you", "") in _idents(name)
    assert "scry_surveil_matters" not in _keys("Opt")


def test_cycling_matters_mode_and_selfref_gate():
    """CR 702.29a: a Cycled / CycledOrDiscarded trigger whose valid_card is
    not SelfRef fires (Astral Slide — null watcher; Archfiend of Ifnir —
    Typed/Another); the "when you cycle THIS card" bonus (Agonasaur Rex —
    SelfRef) is membership, not a cycling-theme payoff."""
    assert ("cycling_matters", "you", "") in _idents("Astral Slide")
    assert ("cycling_matters", "you", "") in _idents("Archfiend of Ifnir")
    assert "cycling_matters" not in _keys("Agonasaur Rex")


def test_exert_matters_vigilance_grant_and_johan_mirror():
    """CR 701.43a + 702.20b: the mass-vigilance enabler (Always Watching —
    generic your-creatures grant, NonToken allowed) and the Johan word
    mirror fire; the Exerted trigger is MEMBERSHIP (Combat Celebrant never
    fires, gate #4) and a subtype-scoped vigilance grant (Pheres-Band
    Warchief's Centaurs) fails the generic-team gate."""
    assert ("exert_matters", "you", "") in _idents("Always Watching")
    assert ("exert_matters", "you", "") in _idents("Johan")
    assert "exert_matters" not in _keys("Combat Celebrant")
    assert "exert_matters" not in _keys("Pheres-Band Warchief")


def test_entered_attacker_mirror_per_clause():
    """CR 302.6 / 603.10a: FULLY STRUCTURAL (ADR-0036/0037 fold — the
    lane-time ``ENTERED_ATTACKER_REGEX`` per-clause read is RETIRED) — a
    trigger whose derived event is an attack/combat-damage event carrying an
    ``EnteredThisTurn``/``SourceEnteredThisTurn`` node anywhere in the
    trigger (Pick Up the Pace, Samut); Cradle to Grave's "destroy ... that
    entered this turn" has no attack/combat-damage TRIGGER and never fires.
    The structural read is a NET RECALL IMPROVEMENT over the retired mirror:
    "Iron Man, Master of Machines"'s "Whenever Iron Man attacks, if an
    artifact entered the battlefield UNDER YOUR CONTROL this turn, draw a
    card" — the mirror's phrase anchor required "entered the battlefield"
    immediately followed by "this turn", missing the "under your control"
    insertion — now fires via the structural read."""
    assert ("entered_attacker", "you", "") in _idents("Pick Up the Pace")
    assert ("entered_attacker", "you", "") in _idents("Samut, Vizier of Naktamun")
    assert ("entered_attacker", "you", "") in _idents("Iron Man, Master of Machines")
    assert "entered_attacker" not in _keys("Cradle to Grave")


def test_saga_matters_lore_and_saga_reference_arms():
    """CR 715.2/715.4 (case law Satsuki: putting a lore counter usually
    triggers the next chapter): a lore-counter manipulation on a NON-Saga
    card (Keldon Warcaller, Satsuki) and a Saga-subtype static reference
    (Barbara Wright's read-ahead grant) fire; a Saga's OWN chapters / ETB
    lore replacement are membership (An Unearthly Child, History of
    Benalia — gate #4), and a multi-choice tutor that merely CAN fetch a
    Saga (Search for Glory — [P16], live-verified no-fire) stays out."""
    for name in ("Keldon Warcaller", "Satsuki, the Living Lore", "Barbara Wright"):
        assert ("saga_matters", "you", "") in _idents(name)
    for name in ("An Unearthly Child", "History of Benalia", "Search for Glory"):
        assert "saga_matters" not in _keys(name)


# ── Batch 12: §B effect-node lanes ───────────────────────────────────────────


def test_life_total_set_player_shaped_target_gate():
    """CR 119.5 + 701.12c (case law Magister Sphinx): SetLifeTotal with a
    PLAYER target, ExchangeLifeTotals, and Double{LifeTotal} fire scope
    "any"; the SetLifeTotal-onto-a-CREATURE-filter misparse family
    (Baffling Defenses — a perpetual P/T set) is vetoed, and a plain
    GainLife (Whispering Snitch) never reaches the lane."""
    assert ("life_total_set", "any", "") in _idents("Magister Sphinx")
    assert ("life_total_set", "any", "") in _idents("Axis of Mortality")
    assert ("life_total_set", "any", "") in _idents("Celestial Mantle")
    assert "life_total_set" not in _keys("Baffling Defenses")
    assert "life_total_set" not in _keys("Whispering Snitch")


def test_unspent_mana_structural_mode_and_mirror():
    """CR 106.4 / 500.5 (case law Kruphix): the StepEndUnspentMana static
    mode (Retain — Upwelling; Transform — Horizon Stone, Kruphix) fires
    structurally; the byte-identical UNSPENT_MANA_REGEX mirror covers the
    burst-rider tail; a plain rock (Sol Ring) never fires."""
    assert ("unspent_mana", "you", "") in _idents("Horizon Stone")
    assert ("unspent_mana", "you", "") in _idents("Upwelling")
    assert ("unspent_mana", "you", "") in _idents("Kruphix, God of Horizons")
    assert "unspent_mana" not in _keys("Sol Ring")


def test_opp_top_exile_direction_gates():
    """CR 406.1: ExileTop whose player is Typed{controller: Opponent}
    (Ashiok, Nightmare Weaver) or a directed Player target (Circu) fires;
    a Controller-resolving player node ([P5]/[P17]) would be self-mill and
    never fires. Ashiok, Wicked Manipulator's pay-life self-exile IS
    Controller-side (a ChangeZone, doubly out) — but its [-7] "target
    player exiles the top X" is a genuine directed ``Player`` ExileTop,
    the SAME typed shape as Circu's, so it fires (a documented deviation
    from the spec's negative: the spec's "resolves to Controller" premise
    was probed false for that node, and a tag-Player veto would drop
    Circu, a live member — parity-before-veto)."""
    assert ("opp_top_exile", "you", "") in _idents("Ashiok, Nightmare Weaver")
    assert ("opp_top_exile", "you", "") in _idents("Circu, Dimir Lobotomist")
    assert ("opp_top_exile", "you", "") in _idents("Ashiok, Wicked Manipulator")


def test_kill_engine_repeatable_creature_gate():
    """CR 305.6 / 701.8: a repeatable-frame single-target creature Destroy
    on a card that is itself a Creature fires LOW (Visara, Avatar of Woe,
    Royal Assassin's qualified "tapped creature" the narrow live regex
    missed rides the same structural read); a one-shot ETB destroy
    (Nekrataal) and a DestroyAll wipe on a noncreature (Wrath of God)
    never fire."""
    for name in ("Visara the Dreadful", "Avatar of Woe", "Royal Assassin"):
        assert ("kill_engine", "you", "") in _idents(name)
    sigs = extract_crosswalk_signals(_tree("Visara the Dreadful"))
    assert all(s.confidence == "low" for s in sigs if s.key == "kill_engine")
    assert "kill_engine" not in _keys("Nekrataal")
    assert "kill_engine" not in _keys("Wrath of God")


# ── Batch 12: §C control / land cluster ──────────────────────────────────────


def test_control_exchange_owned_return_shape_only():
    """CR 701.12b / 108.3: the exile-leaf-with-Owned:you + sibling
    return-to-battlefield chain join fires (Meneldor); Oblivion Sower's
    Owned:TargetPlayer theft-ramp and a plain blink (Cloudshift — controller
    You, no Owned predicate) stay out. The 18 ExchangeControl nodes stay in
    gain_control's country (live-extractor-verified on Gilded Drake /
    Daring Thief — the spec's mandatory parity check)."""
    assert ("control_exchange", "you", "") in _idents("Meneldor, Swift Savior")
    assert "control_exchange" not in _keys("Oblivion Sower")
    assert "control_exchange" not in _keys("Cloudshift")
    # The swap carries its own subject (``control_exchange|you|swap``, Phase D);
    # the bare reclaim ident stays off it.
    assert ("control_exchange", "you", "") not in _idents("Gilded Drake")


def test_control_exchange_excludes_owned_and_controlled_blink():
    """Yorion exiles permanents you OWN **and** CONTROL — own+control is a
    pure value blink (no steal-recovery is possible; CR 108.3 owned vs
    701.12b exchanged control), rules-lawyer-adjudicated blocking in
    batch 12. The veto is the CONJUNCTION on the same filter; Meneldor's
    Owned:You with controller null keeps firing (the steal-recovery
    shape)."""
    assert "control_exchange" not in _keys("Yorion, Sky Nomad")


def test_land_exchange_land_cored_exchange():
    """CR 701.12b: ExchangeControl whose target filters are Land-cored
    fires (Political Trickery, Vedalken Plotter); Gilded Drake's
    creature-for-creature exchange stays out."""
    assert ("land_exchange", "you", "") in _idents("Political Trickery")
    assert ("land_exchange", "you", "") in _idents("Vedalken Plotter")
    assert "land_exchange" not in _keys("Gilded Drake")


def test_land_denial_pure_your_land_phaseout():
    """CR 702.26: PhaseOut whose filter is pure Typed[Land] controller You
    fires (Taniwha); Reality Ripple's Or-filter one-shot and Clever
    Concealment's nonland-permanent phase-out never fire."""
    assert ("land_denial", "you", "") in _idents("Taniwha")
    assert "land_denial" not in _keys("Reality Ripple")
    assert "land_denial" not in _keys("Clever Concealment")


def test_land_protection_widened_animator_and_manland_mirror():
    """CR 613.1d / 305: the b1 animator arm widened to ("you","any")
    controllers fires on the symmetric all-lands animate (Living Plane —
    live-parity: live passes the widened tuple) and the Tier-1 manland
    self-animate structural read (ADR-0036/0037 fold) recovers Restless
    Anchorage; Reality Ripple's phase-out is not an animator."""
    assert ("land_protection", "you", "") in _idents("Living Plane")
    assert ("land_protection", "you", "") in _idents("Restless Anchorage")
    assert "land_protection" not in _keys("Reality Ripple")


def test_land_protection_manland_structural_recovery_and_synth_tail():
    """A genuine RECOVER the deleted mirror missed (Crawling Barrens: no
    "land" word precedes "becomes a 0/0 Elemental creature"), a landish-
    AFFECTED recovery (Genju of the Falls' Aura animates the ENCHANTED
    Island), a bucket-B synth-tail genuine member (Emergent Sequence's
    search-then-animate chain), and three adjudicated land-type-change
    over-fires shed (Gaea's Liege, Graceful Antelope, Tide Shaper — "target
    land becomes a Forest/Plains/Island" is a type change, not an
    animate)."""
    assert ("land_protection", "you", "") in _idents("Crawling Barrens")
    assert ("land_protection", "you", "") in _idents("Genju of the Falls")
    assert ("land_protection", "you", "") in _idents("Emergent Sequence")
    assert "land_protection" not in _keys("Gaea's Liege")
    assert "land_protection" not in _keys("Graceful Antelope")
    assert "land_protection" not in _keys("Tide Shaper")


def test_evasion_denial_ignore_landwalk_mode():
    """CR 702.14: the IgnoreLandwalkForBlocking static mode fires scope
    "opponents" (Great Wall's plainswalk, Crevasse's mountainwalk); a
    single-creature pacify Aura (Pacifism) is not evasion denial."""
    assert ("evasion_denial", "opponents", "") in _idents("Great Wall")
    assert ("evasion_denial", "opponents", "") in _idents("Crevasse")
    assert "evasion_denial" not in _keys("Pacifism")


def test_evasion_denial_static_parse_failure_recovery():
    """CR 509.1b/702.14 — Staff of the Ages's own static parser fails
    ("Creatures with landwalk abilities can be blocked as though they
    didn't have those abilities."), leaving an Unimplemented parse-failure
    residue that is STILL role=effect; the ADR-0038
    clause_grammar.STATIC_TOKENS row recovers it to concept="evasion_denial"
    via recovery.ALLOWLIST, so the SAME typed read the clean
    IgnoreLandwalkForBlocking statics use (Great Wall, Crevasse) picks it
    up — no marker special-case."""
    assert "evasion_denial" in _keys("Staff of the Ages")


# ── Batch 12: §D mirror-parity lanes ─────────────────────────────────────────


def test_animate_artifact_regex_lane_is_retired_for_animate_makers():
    """The ``animate_artifact`` regex lane retired into the structural
    ``animate_makers`` read (CR 613.1d): its animators (Karn, Silver Golem;
    Titania's Song) emit ``animate_makers|you|Artifact`` and nothing emits the
    old key; a bare becomes-an-artifact type conferral (Liquimetal Coating,
    Mycosynth Lattice) adds no Creature type and fires neither."""
    for name in ("Karn, Silver Golem", "Titania's Song"):
        assert ("animate_makers", "you", "Artifact") in _idents(name)
        assert "animate_artifact" not in _keys(name)
    for name in ("Liquimetal Coating", "Mycosynth Lattice"):
        assert not {"animate_artifact", "animate_makers"} & _keys(name)


def test_color_change_mirror_primary():
    """CR 105.3: Tier-1 (ADR-0036/0037 fold — the ``COLOR_CHANGE_REGEX``
    mirror relocated verbatim to a bucket-B ``tree_synthesis`` arm) fires
    (Alchor's Tomb, Distorting Lens); "becomes colorless" (Ancient Kavu)
    is a regex non-match and eternalize's token SetColor (Adorned Pouncer)
    never reaches the lane — the raw structural SetColor read over-fires
    ~94% and stays unported."""
    assert ("color_change", "you", "") in _idents("Alchor's Tomb")
    assert ("color_change", "you", "") in _idents("Distorting Lens")
    assert "color_change" not in _keys("Ancient Kavu")
    assert "color_change" not in _keys("Adorned Pouncer")


def test_type_change_protection_payload_vocab_gate():
    """CR 702.16 + 613.1d: AddKeyword{Protection: {CardType: <arg>}} with a
    vocab-validated creature-subtype arg fires (Gor Muldrak's Salamanders —
    the "phase drops the argument" note was STALE); protection from a COLOR
    (White Knight) never fires."""
    assert ("type_change", "you", "") in _idents("Gor Muldrak, Amphinologist")
    assert "type_change" not in _keys("White Knight")


# ── Batch 12: §E statics / taxes / counters cluster ──────────────────────────


def test_stax_taxes_structural_census():
    """CR 101.2 + 604.1, scope from each static's OWN who/affected node:
    CantAttack onto opponents' creatures (Propaganda), ModifyCost{Raise}
    directed at opponents (Aura of Silence — gate ii's non-you direction),
    MustAttack onto opponents (Fumiko), the opponents-enter-tapped
    replacement (Authority of the Consuls), and the opponent hand-size
    reducer (Gnat Miser) all fire stax_taxes."""
    for name in (
        "Propaganda",
        "Aura of Silence",
        "Fumiko the Lowblood",
        "Authority of the Consuls",
        "Gnat Miser",
    ):
        assert ("stax_taxes", "opponents", "") in _idents(name), name


def test_symmetric_stax_census_and_residue_mirror():
    """CR 604.1: an AllPlayers/unscoped restriction fires symmetric_stax
    (Warmonger Hellkite's MustAttack, Root Maze's symmetric enters-tapped);
    Winter Orb's unparsed "players can't untap" clause rides the
    byte-identical residue mirror; a symmetric COST tax (Sphere of
    Resistance) co-fires stax_taxes (live's stax_tax-kind co-fire)."""
    assert ("symmetric_stax", "each", "") in _idents("Warmonger Hellkite")
    assert ("symmetric_stax", "each", "") in _idents("Root Maze")
    assert ("symmetric_stax", "each", "") in _idents("Winter Orb")
    assert ("symmetric_stax", "each", "") in _idents("Sphere of Resistance")
    assert ("stax_taxes", "opponents", "") in _idents("Sphere of Resistance")


def test_stax_cast_activation_lock_cofire():
    """An AllPlayers cast/activation LOCK is both a symmetric restriction
    and a tax the caster-you cares about (live fires both on Stony
    Silence's CantBeActivated{AllPlayers})."""
    assert ("symmetric_stax", "each", "") in _idents("Stony Silence")
    assert ("stax_taxes", "opponents", "") in _idents("Stony Silence")


def test_stax_pacify_and_untap_blessing_vetoes():
    """Gate (i): the single-creature pacify veto is LOAD-BEARING — Pacifism
    and Arrest (EnchantedBy-predicated restriction statics) open NEITHER
    lane; gate (iii): an untap BLESSING (Seedborn Muse's
    UntapsDuringEachOtherPlayersUntapStep) is not a restriction."""
    for name in ("Pacifism", "Arrest", "Seedborn Muse"):
        ks = _keys(name)
        assert "stax_taxes" not in ks, name
        assert "symmetric_stax" not in ks, name


def test_stax_taxes_add_restriction_prohibit_activity():
    """ADR-0038 W1 batch-4: a one-shot ``AddRestriction`` effect (Silence's
    "your opponents can't cast spells this turn") carries WHOM it hobbles
    on ``restriction.affected_players`` -- a DIFFERENT shape than the
    continuous static census (no ``affected``/``modifications`` pair, so
    :func:`iter_static_defs` never yields it). OpponentsOfSourceController
    -> stax. CR 604.1 / 720."""
    assert ("stax_taxes", "opponents", "") in _idents("Silence")


def test_stax_taxes_createemblem_nested_static():
    """Narset Transcendent's ultimate grants an emblem carrying a nested
    CantBeCast{who: Opponents} static under ``CreateEmblem.statics`` --
    :func:`iter_static_defs` gained "statics" to its field-walk so the
    emblem's granted lock reads structurally (the only field in the
    schema shaped this way, so the extension is safe and narrow)."""
    assert ("stax_taxes", "opponents", "") in _idents("Narset Transcendent")


def test_stax_taxes_target_opponent_controller_value():
    """A filter names its controller "TargetOpponent" for "target opponent
    controls" (Exhaustion's CantUntap) -- the SAME opponent-directed lock
    as the bare "Opponent" value (Propaganda's "an opponent controls"),
    CR 604.1."""
    assert ("stax_taxes", "opponents", "") in _idents("Exhaustion")


def test_stax_taxes_reduce_ability_cost_opponent_scoped():
    """Eidolon of Obstruction's "loyalty abilities of planeswalkers your
    opponents control cost {1} more to activate" is a KEYWORD-scoped cost
    tax (``ReduceAbilityCost{mode: Raise}``) -- the ``ModifyCost{Raise}``
    sibling for a named-ability-kind cost raise, explicitly opponent-
    controller-gated. CR 601.2f."""
    assert ("stax_taxes", "opponents", "") in _idents("Eidolon of Obstruction")


def test_stax_taxes_reduce_ability_cost_unscoped_excluded():
    """An UNSCOPED ``ReduceAbilityCost{Raise}`` (Suppression Field's bare
    "activated abilities cost {2} more to activate unless they're mana
    abilities", ctrl None) does NOT co-fire stax_taxes -- unlike
    ModifyCost{Raise}'s unscoped-tax co-fire (Sphere of Resistance), this
    mode requires an explicit opponent controller (measured cw_only
    over-fire; a single-target Aura cost tax like Oppressive Rays' carries
    no controller tag either and is excluded by the same narrow gate)."""
    assert "stax_taxes" not in _keys("Suppression Field")


def test_stax_taxes_grammar_recovery_dynamic_threshold():
    """Lavinia, Azorius Renegade's "Each opponent can't cast noncreature
    spells with mana value greater than the number of lands that player
    controls" is a DYNAMIC-threshold restriction phase's own static parser
    can't build, leaving an Unimplemented parse-failure residue. The
    ADR-0038 clause-grammar STATIC_TOKENS "opponents? can't cast" idiom
    re-decorates it straight to the real "stax_taxes" concept (no
    synth_* marker)."""
    assert ("stax_taxes", "opponents", "") in _idents("Lavinia, Azorius Renegade")


def test_stax_taxes_punisher_third_party_possessive():
    """A SelfRef combat restriction ("~ can't attack or block unless an
    opponent has eight or more cards in THEIR graveyard" -- Relic Golem)
    is normally a self-drawback, not a lock on opponents -- but its own
    clause names a third party's zone, mirroring old-IR's broad
    third-party-possessive scope repair (supplement._BROAD_THIRD_PARTY)
    byte-for-byte."""
    assert ("stax_taxes", "opponents", "") in _idents("Relic Golem")


def test_keyword_counter_kind_gate_and_mirror():
    """CR 122.1b: a place/remove of a counter whose kind is in the live
    _KEYWORD_COUNTER_KINDS closed set fires scope "any" (Arwen, Mortal
    Queen's indestructible enters-with + remove-as-cost); the
    counter-kind-dropped choice tail (Wingfold Pteron) rides the
    KEYWORD_COUNTER_REGEX mirror; a stun counter (Icebind Pillar — CR
    122.1d, a replacement-maker, not a 122.1b keyword counter) and a plain
    +1/+1 placement (Cathedral Acolyte) never fire."""
    assert ("keyword_counter", "any", "") in _idents("Arwen, Mortal Queen")
    assert ("keyword_counter", "any", "") in _idents("Wingfold Pteron")
    assert "keyword_counter" not in _keys("Icebind Pillar")
    assert "keyword_counter" not in _keys("Cathedral Acolyte")


def test_counter_grants_kw_pred_kind_and_controller_gates():
    """A keyword granted to YOUR creatures that HAVE a counter — the
    Counters predicate of kind P1P1 (Bramblewood Paragon) or the
    kind-agnostic Any (Cathedral Acolyte's ward) with controller You;
    an enters-with-counter chooser (Wingfold Pteron) and a plain team
    grant with no Counters predicate (Always Watching) never fire."""
    assert ("counter_grants_kw", "you", "") in _idents("Bramblewood Paragon")
    assert ("counter_grants_kw", "you", "") in _idents("Cathedral Acolyte")
    assert "counter_grants_kw" not in _keys("Wingfold Pteron")
    assert "counter_grants_kw" not in _keys("Always Watching")


def test_counter_distribute_structural_marker_and_mirror():
    """CR 115.7f + 601.2d: the mass PutCounterAll P1P1 onto your creatures
    (Cathars' Crusade), the typed distribute marker phase v0.9.0 DOES carry
    (Verdurous Gearhulk — the spec's [P-fold] claim was stale; the mirror
    co-fires), and the enters-with-ADDITIONAL replacement (Bramblewood
    Paragon, mirror arm) fire; a SELF-enters-with (Endless One —
    self_counter_grow country) and a lore-kind PutCounterAll (Satsuki)
    never fire."""
    assert ("counter_distribute", "you", "") in _idents("Cathars' Crusade")
    assert ("counter_distribute", "you", "") in _idents("Verdurous Gearhulk")
    assert ("counter_distribute", "you", "") in _idents("Bramblewood Paragon")
    assert "counter_distribute" not in _keys("Endless One")
    assert "counter_distribute" not in _keys("Satsuki, the Living Lore")


# ── Batch 12: §F reference / condition lanes ─────────────────────────────────


def test_superfriends_matters_condition_site_only():
    """CR 306.5: a condition-site Planeswalker filter with controller not
    Opponent fires (Historian of Zhalfir's ControlsType, Arisen Gorgon's
    IsPresent) and the named-planeswalker activation gate reads typed
    (Companion of the Trials' YouControlNamedPlaneswalker — a logged add
    over live's projection); a target-matching removal condition
    (Chandra's Defeat — TargetMatchesFilter), a PW-removal effect target
    (Hero's Downfall), and BEING a planeswalker (Jace Beleren) never
    fire."""
    assert ("superfriends_matters", "you", "") in _idents("Historian of Zhalfir")
    assert ("superfriends_matters", "you", "") in _idents("Arisen Gorgon")
    assert ("superfriends_matters", "you", "") in _idents("Companion of the Trials")
    assert "superfriends_matters" not in _keys("Chandra's Defeat")
    assert "superfriends_matters" not in _keys("Hero's Downfall")
    assert "superfriends_matters" not in _keys("Jace Beleren")


def test_superfriends_matters_skips_whenever_event_recipients():
    """A WheneverEvent damage-watcher condition carries the combat-damage
    RECIPIENT list Or[Player, Planeswalker] (an attacked opposing
    planeswalker per CR 506.2) — that is event plumbing, not a
    planeswalker-you-control reference. The scan stops at WheneverEvent
    subtrees (rules-lawyer-adjudicated blocking, batch 12); Hunter's
    Insight and Flitterwing Nuisance stay out while the condition-site
    positives above keep firing."""
    assert "superfriends_matters" not in _keys("Hunter's Insight")
    assert "superfriends_matters" not in _keys("Flitterwing Nuisance")


@pytest.mark.parametrize(
    ("name", "lands_on"),
    [
        ("Comeuppance", "damage_prevention"),  # "to you and planeswalkers you control"
        ("Take the Bait", "damage_prevention"),
        ("Gideon's Sacrifice", "damage_redirect"),  # a creature or planeswalker
        ("Promise of Loyalty", "pillowfort"),  # can't attack you or planeswalkers
        ("Orzhov Advokist", "pillowfort"),
        ("Rite of the Raging Storm", "pillowfort"),
        ("Archangel of Tithes", "pillowfort"),
        ("Vow of Duty", "pillowfort"),
        ("Soul Snare", "exile_removal"),  # attacking you or a planeswalker
        ("Blood Reckoning", "lifeloss_makers"),  # attacks you or a planeswalker
    ],
)
def test_superfriends_matters_attackable_pair_is_not_a_tell(name, lands_on):
    """CR 506.2: the defending player and the planeswalkers they control may
    be attacked, so a fog, an attack tax/ban or a defensive attack trigger
    names "you or planeswalkers you control" as the standard wording for
    YOU. That protects the player, it doesn't pay off planeswalkers — the
    Blame Game precon (Nelly Borca) read seven such cards as a Superfriends
    sub-theme. Each lands on its real lane instead."""
    keys = _keys(name)
    assert "superfriends_matters" not in keys
    assert lands_on in keys


@pytest.mark.parametrize(
    "name",
    [
        "The Chain Veil",  # GrantExtraLoyaltyActivations
        "Oath of Teferi",  # bucket-B: activate loyalty abilities twice
        "Carth the Lion",  # a planeswalker you control dies
        "Onakke Oathkeeper",  # can't attack planeswalkers you control (alone)
        "Oath of Kaya",  # attacks a planeswalker you control (alone)
    ],
)
def test_superfriends_matters_real_payoffs_still_fire(name):
    """The pair veto above keeps the real planeswalker payoffs: loyalty
    engines, a planeswalker-death trigger, and a restriction or trigger
    that names planeswalkers ALONE (no "you or")."""
    assert ("superfriends_matters", "you", "") in _idents(name)


def test_commander_matters_filter_property_not_metadata():
    """CR 903.3: the IsCommander filter property fires (Bastion Protector,
    Anara); the card-level is_commander/brawl_commander metadata flags are
    NEVER read — a legendary creature with no commander reference (Visara)
    stays out (eligibility is not caring)."""
    assert ("commander_matters", "you", "") in _idents("Bastion Protector")
    assert ("commander_matters", "you", "") in _idents("Anara, Wolvid Familiar")
    assert "commander_matters" not in _keys("Visara the Dreadful")


def test_big_hand_makers_modes_and_reducer_quirk():
    """CR 402.2: the NoMaximumHandSize static mode (Reliquary Tower,
    Kruphix) and the MaximumHandSize{SetTo/AdjustedBy} family fire — the
    reducers (Cursed Rack, Gnat Miser) are kept by live's mirror parity
    (the spec's mandatory reducer-quirk check; logged for a future lane
    split); Time Stop's reminder-only "maximum hand size" is stripped and
    never fires."""
    assert ("big_hand_makers", "you", "") in _idents("Reliquary Tower")
    assert ("big_hand_makers", "you", "") in _idents("Kruphix, God of Horizons")
    assert ("big_hand_makers", "you", "") in _idents("Cursed Rack")
    assert ("big_hand_makers", "you", "") in _idents("Gnat Miser")
    assert "big_hand_makers" not in _keys("Time Stop")


def test_big_hand_matters_your_hand_operand():
    """CR 402.2: a HandSize operand reading YOUR hand fires — the dynamic
    P/T pair (Maro, Psychosis Crawler), the threshold condition (Akki
    Underling), and Body of Knowledge fires BOTH halves; a "discards down
    to"-style end-the-turn card (Time Stop) and the opponent-hand reducer
    (Gnat Miser — [P5], no your-hand operand) never fire matters."""
    assert ("big_hand_matters", "you", "") in _idents("Maro")
    assert ("big_hand_matters", "you", "") in _idents("Psychosis Crawler")
    assert ("big_hand_matters", "you", "") in _idents("Akki Underling")
    bok = _keys("Body of Knowledge")
    assert {"big_hand_matters", "big_hand_makers"} <= bok
    assert "big_hand_matters" not in _keys("Time Stop")
    assert "big_hand_matters" not in _keys("Gnat Miser")


def test_vehicles_matter_arms_and_membership_gates():
    """CR 301.7 + 702.122: the Crews trigger (Gearshift Ace), the
    vehicle-subtype static (Aeronaut Admiral; Depala's "Each Vehicle you
    control" — a structural add over live's plural-literal miss, logged),
    and the Vehicle graveyard-recursion (Greasefang) fire; a card that IS
    a Vehicle never fires from its own nodes — BecomesCrewed/SelfRef
    (Ghost Ark) and a plain Vehicle (Smuggler's Copter) stay out."""
    assert ("vehicles_matter", "you", "") in _idents("Gearshift Ace")
    assert ("vehicles_matter", "you", "") in _idents("Aeronaut Admiral")
    assert ("vehicles_matter", "you", "") in _idents("Depala, Pilot Exemplar")
    assert ("vehicles_matter", "you", "") in _idents("Greasefang, Okiba Boss")
    assert "vehicles_matter" not in _keys("Ghost Ark")
    assert "vehicles_matter" not in _keys("Smuggler's Copter")


def test_vehicles_matter_bucket_b_synth_tail():
    """Tier-1 (ADR-0036/0037 fold): Anchor to Reality's "Equipment or
    Vehicle card" tutor is the residual crew/Vehicle idiom arms a-c miss —
    the deleted ``VEHICLES_MATTER_REGEX`` mirror relocated to a bucket-B
    ``tree_synthesis`` arm, gap-gated against the same three arms."""
    assert ("vehicles_matter", "you", "") in _idents("Anchor to Reality")


# ── Batch 12: batch-11 adjudicated follow-ups ────────────────────────────────


def test_typed_spellcast_static_cost_reduction_arm():
    """Follow-up (a): the STATIC tribal cost-reduction form (CR 601.2f
    couples the discount to the cast event) — a ModifyCost{Reduce} whose
    spell_filter carries a vocab creature subtype and whose affected is
    your cards emits typed_spellcast with the subject (Goblin Warchief);
    the self-discount (Avatar of Woe — affected SelfRef, no spell_filter
    subtype) never fires; the existing cost_reduction firing is
    unchanged."""
    assert ("typed_spellcast", "you", "Goblin") in _idents("Goblin Warchief")
    assert ("cost_reduction", "you", "") in _idents("Goblin Warchief")
    assert "typed_spellcast" not in _keys("Avatar of Woe")


def test_tap_down_defending_player_and_gated_target_player():
    """Follow-up (b): SetTapState{Tap} onto a DefendingPlayer-controlled
    filter fires unconditionally (Master of Diversion, Sidar Jabari — CR
    506.2 makes it opponent-directed) and a TargetPlayer-controlled filter
    fires ONLY under an attack/damage-trigger unit (Hammers of Moradin);
    the one-shot/activated TargetPlayer MASS taps (Sleep, Dawnglare Invoker)
    fire too since Phase D (2026-10-23): a scope-``All`` tap of a target
    player's board is opponent-directed (detriment-directed targeting)."""
    assert ("tap_down", "opponents", "") in _idents("Master of Diversion")
    assert ("tap_down", "opponents", "") in _idents("Sidar Jabari")
    assert ("tap_down", "opponents", "") in _idents("Hammers of Moradin")
    assert ("tap_down", "opponents", "") in _idents("Sleep")
    assert ("tap_down", "opponents", "") in _idents("Dawnglare Invoker")


def test_tap_down_target_opponent_and_skip_next_step():
    """ADR-0037/0038 W3: ``TargetOpponent`` ("tap all creatures TARGET
    OPPONENT controls" — Assassin Gauntlet) joins the always-opponent set
    unconditionally; ``SkipNextStep{step: Untap}`` (a phase v0.20 addition,
    CR 502.3) is a DISTINCT effect from SetTapState — "each opponent skips
    their next untap step" (Brine Elemental) fires via the wrapper's own
    ``player_scope`` actor, not the effect's own ``target`` (which reads
    Controller, the per-opponent iteration variable)."""
    assert ("tap_down", "opponents", "") in _idents("Assassin Gauntlet")
    assert ("tap_down", "opponents", "") in _idents("Brine Elemental")


def test_tap_down_opponents_turn_mis_stamp():
    """ADR-0037/0038 W3: phase mis-stamps ``controller: You`` on "at the
    beginning of combat on each OPPONENT'S TURN, tap target creature that
    player controls" (Citadel Siege's Dragons chapter — the SAME
    per-iteration-variable mis-stamp class as RevealUntil's [P28] "their
    library" bug), recovered via the unit's own raw text."""
    assert ("tap_down", "opponents", "") in _idents("Citadel Siege")


def test_tap_down_parent_target_clause_fallback_and_self_tap_no_fire():
    """ADR-0037/0038 W3: a ``ParentTarget`` sub-effect whose real target
    filter lives on an earlier SIBLING in the SequentialSibling chain
    ("tap target creature an opponent controls and put a stun counter on
    it" — Mind Spiral) is read via the DIRECT owning wrapper's own
    ISOLATED clause text, narrowed to the sentence naming "tap". Dread
    Cacodemon's "destroy all creatures your opponents control, then tap
    all OTHER creatures YOU control" must NOT fire — the tap's own
    controller is You and its DIRECT owning wrapper carries no isolated
    clause text of its own, so the unrelated sibling "opponents control"
    phrase (attributable to the destroy, not the tap) is never consulted
    (a corpus-verified over-fire class this sentence-isolation fixes)."""
    assert ("tap_down", "opponents", "") in _idents("Mind Spiral")
    assert "tap_down" not in _keys("Dread Cacodemon")


def test_tap_down_triggering_player_opponent_scoped_watcher():
    """ADR-0037/0038 W3: a trigger whose OWN watched-object filter is
    opponent-scoped (Mana Web: "whenever a land AN OPPONENT controls is
    tapped for mana, tap all lands THAT PLAYER controls" — a
    ``controller: You`` mis-stamp on the SAME idiom War's Toll's
    ``TriggeringPlayer`` carries structurally) fires via
    ``valid_card.controller == "Opponent"`` on the trigger unit — the
    bound "you"/"that player" IS that opponent by definition."""
    assert ("tap_down", "opponents", "") in _idents("Mana Web")


def test_tap_down_per_opponent_multi_target_and_no_residue_fallback():
    """ADR-0037/0038 W3: a "for each opponent, tap up to one target
    creature THAT PLAYER controls" loop reads structurally two ways —
    Juvenile Mist Dragon's wrapper carries a real ``multi_target.max``
    scaled by opponent COUNT (``PlayerCount`` qty filtered to
    ``Opponent`` — CR 506.4's "each opponent" default), while Omega,
    Heartless Evolution's Wave Cannon drops the per-opponent loop
    structure ENTIRELY (a genuine no-residue class phase's own parser
    swallows — the SAME class dig_until's own no-residue fallback
    recovers), caught only by the tightly-scoped whole-card idiom match."""
    assert ("tap_down", "opponents", "") in _idents("Juvenile Mist Dragon")
    assert ("tap_down", "opponents", "") in _idents("Omega, Heartless Evolution")


def test_tap_down_skip_next_step_detriment_directed_targeting():
    """ADR-0038 deferral sweep unit 5 (Dan's detriment-directed-targeting
    principle, 2026-07-10): Yosei, the Morning Star's "target player skips
    their next untap step" is a bare targeted-player ``SkipNextStep``
    recipient (tag ``Player``, not one of the existing Opponent/
    DefendingPlayer/TriggeringPlayer-in-attack-trigger arms) — opponent-
    directed for signal purposes via ``detriment_directed_scope`` even
    though CR 603.3d lets the controller legally target themself. Avizoa's
    "You skip your next untap step" as a self-paid activation COST for a
    pump (``target=Controller()``) is the no-fire control: a genuinely
    self-directed, non-detrimental-in-context shape that
    ``detriment_directed_scope`` correctly reads as "you", never
    "opponents"."""
    assert ("tap_down", "opponents", "") in _idents("Yosei, the Morning Star")
    assert "tap_down" not in _keys("Avizoa")


def test_tap_down_casting_restriction_oracle_fallback():
    """ADR-0037/0038 W3: Delirium's "Cast this spell only during an
    opponent's turn" restriction is a card-level ``casting_restrictions``
    field with no ability/wrapper description anywhere to carry it — the
    ``controller: You`` mis-stamped "Tap target creature that player
    controls" clause is recovered via the LAST-RESORT whole-card oracle
    fallback (single-ability spell, so no sibling-clause misattribution
    risk — see ``_tap_owner_text``)."""
    assert ("tap_down", "opponents", "") in _idents("Delirium")


# ADR-0038 W3 batch 2 unit 8 (the tap_down measured-residual follow-up):
# two ALREADY-correct cw_only gains, newly pinned (both were already firing
# before this batch, via precedents documented at their own arm's call
# site — Icingdeath via the GrantTrigger-in-a-created-Token arm, Kang
# Dynasty via the "for each opponent, tap ... TargetPlayer controls"
# multi_target arm), a genuine last-resort recovery, and an adjudicated
# shed.
def test_tap_down_grant_trigger_in_created_token():
    """Icingdeath, Frost Tyrant's death trigger creates an Equipment token
    whose OWN static_abilities nests a GrantTrigger ("whenever equipped
    creature attacks, tap target creature defending player controls") —
    the SAME GrantTrigger-in-Attacks-trigger arm Grasp of the Hieromancer
    already reads, just three levels deeper (Token.static_abilities ->
    GrantTrigger.trigger.execute.effect)."""
    assert ("tap_down", "opponents", "") in _idents("Icingdeath, Frost Tyrant")


def test_tap_down_saga_chapter_per_opponent_target_player():
    """Kang Dynasty's Saga chapters I/II ("For each opponent, tap up to
    one target creature that player controls") carry the SetTapState's
    TargetPlayer controller with a multi_target.max scaled by opponent
    COUNT (PlayerCount{filter: Opponent}) — the same per-opponent
    multi_target arm Juvenile Mist Dragon already reads."""
    assert ("tap_down", "opponents", "") in _idents("Kang Dynasty")


def test_tap_down_stickers_mechanic_text_idiom():
    """Unhinged Beast Hunt's Stickers-mechanic ability ("Whenever ~
    attacks, tap each creature an opponent controls with the same power
    and/or same toughness as ~") defeats phase's parser entirely (an
    Unimplemented "unknown"-name residue — the {TK} placeholder-pip
    syntax, no SetTapState node anywhere in the tree) — last-resort
    whole-card text idiom, corpus-verified singleton (the only
    commander-legal card with this exact phrase)."""
    assert ("tap_down", "opponents", "") in _idents("Unhinged Beast Hunt")


def test_tap_down_excludes_self_targeted_tap_as_removal_cost():
    """Teferi Akosa of Zhalfir's loyalty -3 ("Tap any number of untapped
    creatures YOU CONTROL. When you do, shuffle target nonland permanent
    an opponent controls...") taps YOUR OWN creatures as a COST enabling
    an unrelated removal effect (the shuffled permanent, not the tapped
    creatures, is opponent-controlled) — the typed ``controller: You``
    gate on the SetTapState's own target already correctly excludes this;
    legacy's category-based "any tap effect credits tap_down regardless
    of direction" read is a miscredit, adjudicated as a SHED (not a
    genuine gap)."""
    assert "tap_down" not in _keys("Teferi Akosa of Zhalfir")


# ── Batch 13: §A pure Scryfall-keyword field-lookups ─────────────────────────


def test_companion_keyword_bearer_vs_doctors_companion():
    """CR 702.139: the Companion keyword fires the deckbuild-constraint lane
    (Lurrus); "Doctor's companion" is the PARTNER family (Rose Tyler) and
    deliberately never fires companion_keyword."""
    assert ("companion_keyword", "you", "") in _idents("Lurrus of the Dream-Den")
    ks = _keys("Rose Tyler")
    assert "companion_keyword" not in ks
    assert "partner_background" in ks


def test_has_banding_bearer_and_granter():
    """CR 702.22: the Banding keyword bearer fires (Timber Wolves), and so does
    the keyword-LESS banding GRANTER (Baton of Morale — AddKeyword{Banding}):
    a banding commander wants both (Phase D, 2026-10-23, ``_granted_banding``)."""
    assert ("has_banding", "you", "") in _idents("Timber Wolves")
    assert ("has_banding", "you", "") in _idents("Baton of Morale")


def test_has_dash_sole_keyword_producer():
    """CR 702.109: the Dash keyword array is the SOLE producer (Zurgo
    Bellstriker); a haste granter (Goblin Motivator) never fires."""
    assert ("has_dash", "you", "") in _idents("Zurgo Bellstriker")
    assert "has_dash" not in _keys("Goblin Motivator")


def test_has_enlist_keyword_bearer():
    """CR 702.154: the Enlist bearer fires (Argivian Cavalier); a tapper
    outlet that merely taps creatures (Springleaf Drum) never fires."""
    assert ("has_enlist", "you", "") in _idents("Argivian Cavalier")
    assert "has_enlist" not in _keys("Springleaf Drum")


def test_specialize_matters_digital_lane():
    """DD4 (digital supplement): the Specialize bearer fires (Gale — the
    Historic Brawl lane); "Choose a background" (Faceless One) routes to
    the partner lane, never specialize."""
    assert ("specialize_matters", "you", "") in _idents("Gale, Conduit of the Arcane")
    ks = _keys("Faceless One")
    assert "specialize_matters" not in ks
    assert "partner_background" in ks


def test_alt_cost_keyword_three_strings():
    """CR 118/601 + 702.190a/.188a/.187a-c: Sneak / Web-slinging / Mayhem
    bearers fire; a TEXTUAL alternative cost (Force of Will) and Dash (a
    separate lane) never fire."""
    for name in (
        "Elektra, Daughter of the Hand",
        "Spider-UK",
        "Green Goblin, Back for More",
    ):
        assert ("alt_cost_keyword", "you", "") in _idents(name), name
    assert "alt_cost_keyword" not in _keys("Force of Will")
    assert "alt_cost_keyword" not in _keys("Zurgo Bellstriker")


def test_partner_background_family_and_negatives():
    """CR 702.124/.124a/.124k/.124m/.124i: Partner (Thrasios), Doctor's
    companion (Rose Tyler), Choose a Background (Abdel Adrian) all fire;
    Companion (Lurrus) is the separate lane and an actual Background CARD
    (Raised by Giants — the lane is the commander side) never fires."""
    for name in ("Thrasios, Triton Hero", "Rose Tyler", "Abdel Adrian, Gorion's Ward"):
        assert ("partner_background", "you", "") in _idents(name), name
    assert "partner_background" not in _keys("Lurrus of the Dream-Den")
    assert "partner_background" not in _keys("Raised by Giants")


# ── Batch 13: §B keyword + top-up lanes ──────────────────────────────────────


def test_madness_matters_keyword_and_grant_anchor():
    """CR 702.35: the Madness bearer (Anje's Ravager), the keyword-less
    "has madness" GRANTER (Falkenrath Gorger — v0.9.0 FAILED static, raw
    survives) and the "if it has madness" payoff (Anje Falkenrath) fire;
    a discard-exile-play engine with no madness text (Containment
    Construct) never fires."""
    assert ("madness_matters", "you", "") in _idents("Anje's Ravager")
    assert ("madness_matters", "you", "") in _idents("Falkenrath Gorger")
    assert ("madness_matters", "you", "") in _idents("Anje Falkenrath")
    assert "madness_matters" not in _keys("Containment Construct")


def test_affinity_type_keyword_and_castwith_static():
    """CR 702.41: the Affinity bearer (Qumulox) and the keyword-less
    granter's CastWithKeyword{Affinity} static (Tezzeret, Master of the
    Bridge) fire — subject stays "" (the type travels in serve prose);
    a generic cost reducer (Foundry Inspector) never fires."""
    assert ("affinity_type", "you", "") in _idents("Qumulox")
    assert ("affinity_type", "you", "") in _idents("Tezzeret, Master of the Bridge")
    assert "affinity_type" not in _keys("Foundry Inspector")


def test_scavenge_fuel_keyword_and_addkeyword_granter():
    """CR 702.97: the Scavenge bearer (Dreg Mangler) and the clean
    AddKeyword{Scavenge} granter (Varolz) fire; a graveyard hoser
    (Deathrite Shaman) never fires."""
    assert ("scavenge_fuel", "you", "") in _idents("Dreg Mangler")
    assert ("scavenge_fuel", "you", "") in _idents("Varolz, the Scar-Striped")
    assert "scavenge_fuel" not in _keys("Deathrite Shaman")


def test_has_soulbond_keyword_and_reference_tail():
    """CR 702.95: the Soulbond bearer (Silverblade Paladin) and the
    1-card keyword-less reference (Flowering Lumberknot — condition-text
    only) fire; a support pairer (Together Forever) never fires."""
    assert ("has_soulbond", "you", "") in _idents("Silverblade Paladin")
    assert ("has_soulbond", "you", "") in _idents("Flowering Lumberknot")
    assert "has_soulbond" not in _keys("Together Forever")


def test_has_mutate_keyword_and_condition_tail_pins_gap():
    """CR 702.140: the Mutate bearer (Otrimi) and the "if it has mutate"
    condition payoff (Pollywog Symbiote) fire; Essence Symbiote (a genuine
    mutate payoff with a clean v0.9.0 Mutates trigger) is NOT in the live
    pop — the negative pins the parity boundary AND documents the gap
    (candidate adjudicated widen, not part of this port)."""
    assert ("has_mutate", "you", "") in _idents("Otrimi, the Ever-Playful")
    assert ("has_mutate", "you", "") in _idents("Pollywog Symbiote")
    assert "has_mutate" not in _keys("Essence Symbiote")


def test_has_ninjutsu_both_keywords_and_satoru():
    """CR 702.49: Ninjutsu (Higure), Commander ninjutsu (Yuriko) and the
    keyword-less granter's AddKeyword{Ninjutsu} static (Satoru Umezawa)
    fire; an unblockable enabler (Key to the City) never fires."""
    assert ("has_ninjutsu", "you", "") in _idents("Higure, the Still Wind")
    assert ("has_ninjutsu", "you", "") in _idents("Yuriko, the Tiger's Shadow")
    assert ("has_ninjutsu", "you", "") in _idents("Satoru Umezawa")
    assert "has_ninjutsu" not in _keys("Key to the City")


def test_has_undying_persist_keywords_grants_and_name_trap():
    """CR 702.93 (undying) / 702.79 (persist): the bearers (Butcher Ghoul,
    Puppeteer Clique), the AddKeyword granters (Mikaeus{Undying}, Cauldron
    of Souls{Persist}) fire; Persistent Petitioners (name-substring trap —
    both gates immune) never fires."""
    assert ("has_undying_persist", "you", "") in _idents("Butcher Ghoul")
    assert ("has_undying_persist", "you", "") in _idents("Puppeteer Clique")
    assert ("has_undying_persist", "you", "") in _idents("Mikaeus, the Unhallowed")
    assert ("has_undying_persist", "you", "") in _idents("Cauldron of Souls")
    assert "has_undying_persist" not in _keys("Persistent Petitioners")


def test_has_devour_keyword_and_token_profile_tail():
    """CR 702.82: the Devour bearer (Mycoloth) and the token-profile tail
    (Dragon Broodmother — token keywords carry {Devour: 2}) fire; a sac
    outlet (Viscera Seer) never fires."""
    assert ("has_devour", "you", "") in _idents("Mycoloth")
    assert ("has_devour", "you", "") in _idents("Dragon Broodmother")
    assert "has_devour" not in _keys("Viscera Seer")


def test_has_changeling_keyword_typed_reads_and_clone_negative():
    """CR 702.73: the Changeling bearer (Chameleon Colossus), the
    token-profile Changeling (Maskwood Nexus) and the AddAllCreatureTypes
    modification (Mistform Ultimus) fire; Clone (no changeling /
    every-creature-type text) never fires."""
    assert ("has_changeling", "you", "") in _idents("Chameleon Colossus")
    assert ("has_changeling", "you", "") in _idents("Maskwood Nexus")
    assert ("has_changeling", "you", "") in _idents("Mistform Ultimus")
    assert "has_changeling" not in _keys("Clone")


def test_myriad_grant_keyword_and_addkeyword_granters():
    """CR 702.116: the Myriad bearer (Herald of the Host), the
    AddKeyword{Myriad} granter (Blade of Selves) and the copy-EXCEPTION
    conferral (Muddle — "except it has myriad" rides the copy node's
    additional_modifications, CR 707.9a) fire; a nonlegendary copy-maker
    with no myriad (Helm of the Host) never fires."""
    assert ("myriad_grant", "you", "") in _idents("Herald of the Host")
    assert ("myriad_grant", "you", "") in _idents("Blade of Selves")
    assert ("myriad_grant", "you", "") in _idents("Muddle, the Ever-Changing")
    assert "myriad_grant" not in _keys("Helm of the Host")


# ── Batch 13: §C structural arms ─────────────────────────────────────────────


def test_boast_matters_typed_nodes_only():
    """CR 702.142: the KeywordAbilityActivated{Boast} trigger mode
    (Frenzied Raider) and the ModifyActivationLimit{keyword: boast} static
    (Birgi face record) fire; the BEARER (Varragoth → ported boast_makers)
    must NOT fire the payoff lane. The ModifyActivationLimit guard is
    keyword=="boast" (Wonder Man carries keyword "power-up")."""
    assert ("boast_matters", "you", "") in _idents("Frenzied Raider")
    assert ("boast_matters", "you", "") in _idents("Birgi, God of Storytelling")
    ks = _keys("Varragoth, Bloodsky Sire")
    assert "boast_matters" not in ks
    assert "boast_makers" in ks


def test_cascade_matters_typed_reads_and_multicascade_quirk():
    """CR 702.85: CastWithKeyword{Cascade} (Maelstrom Nexus), the "as you
    cascade" anchor (Averna) and the DELIBERATE multi-cascade-body quirk
    ("cascade, cascade" — Apex Devastator, ported as-is) fire; the
    single-cascade bearer (Bloodbraid Elf → cascade_makers) stays out."""
    assert ("cascade_matters", "you", "") in _idents("Maelstrom Nexus")
    assert ("cascade_matters", "you", "") in _idents("Averna, the Chaos Bloom")
    assert ("cascade_matters", "you", "") in _idents("Apex Devastator")
    ks = _keys("Bloodbraid Elf")
    assert "cascade_matters" not in ks
    assert "cascade_makers" in ks


def test_convoke_matters_cast_trigger_anchor_only():
    """CR 702.51: a cast_spell trigger whose sentence carries "convoke"
    fires (Kasla — herself a Convoke bearer; Joyful Stormsculptor); the
    bearer (Chord of Calling → convoke_makers) and the CastWithKeyword
    granter (Chief Engineer → spell_keyword_grant, verified live) never
    fire the payoff lane."""
    assert ("convoke_matters", "you", "") in _idents("Kasla, the Broken Halo")
    assert ("convoke_matters", "you", "") in _idents("Joyful Stormsculptor")
    ks = _keys("Chord of Calling")
    assert "convoke_matters" not in ks
    assert "convoke_makers" in ks
    cks = _keys("Chief Engineer")
    assert "convoke_matters" not in cks
    assert "spell_keyword_grant" in cks


def test_curse_matters_reads_a_curse_subject():
    """CR 205.3h: a trigger watching Curses (Lynde), an effect acting on Curses
    (Witchbane Orb — typed again since phase v0.118.0) and a search for a Curse
    card (Bitterheart Witch; Curse of Misfortunes, whose search filter carries
    the subtype since phase v0.131.0) fire; MEMBERSHIP stays out — Cruel
    Reality (an Aura Curse CARD) never fires."""
    assert ("curse_matters", "you", "") in _idents("Lynde, Cheerful Tormentor")
    assert ("curse_matters", "you", "") in _idents("Witchbane Orb")
    assert ("curse_matters", "you", "") in _idents("Bitterheart Witch")
    assert ("curse_matters", "you", "") in _idents("Curse of Misfortunes")
    assert "curse_matters" not in _keys("Cruel Reality")


def test_foretell_matters_foretold_predicate_only():
    """CR 702.143: the typed Foretold-predicate read fires (Niko Defies
    Destiny — the property nests inside the count operand's filter);
    bearers AND granters/payoff-triggers ride the PORTED foretell_makers
    (Ranar, Glorious Protector) and never fire the matters lane."""
    assert ("foretell_matters", "you", "") in _idents("Niko Defies Destiny")
    # Ranar (keyword-less payoff-trigger granter) rides foretell_makers
    # live-side via the projection marker — a documented pre-existing b5
    # live_only residue crosswalk-side; the batch-13 gate is that he never
    # fires the matters lane.
    assert "foretell_matters" not in _keys("Ranar the Ever-Watchful")
    gks = _keys("Glorious Protector")
    assert "foretell_matters" not in gks
    assert "foretell_makers" in gks


def test_keyword_soup_per_site_count_and_same_true_absorb():
    """CR 702: >=5 DISTINCT evergreen AddKeyword mods within ONE ability
    site fire (Odric's 13 under one trigger execute; Chromanticore's bestow
    static's 5); the "same is true" absorb arm catches the collapsed
    keyword-copy idiom (Urborg Scavengers); a 4-keyword equipment (Sword
    of Vengeance) and a single conditional grant (Lightwalker) never
    fire. Cairn Wanderer is a Changeling whose keywords are CONDITIONAL on
    graveyard contents ("has flying as long as a creature with flying is in
    a graveyard…"); at the v0.15.0 pin phase re-parses that idiom out of the
    flat >=5-AddKeyword shape, so it fires has_changeling (it IS a changeling)
    but no longer keyword_soup — an acceptable churn, the lane's positive
    coverage stays on Odric/Chromanticore/Urborg."""
    assert ("keyword_soup", "you", "") in _idents("Odric, Lunarch Marshal")
    cks = _keys("Cairn Wanderer")
    assert "has_changeling" in cks
    assert "keyword_soup" not in cks  # v0.15.0 re-parse (conditional-GY-keyword)
    assert ("keyword_soup", "you", "") in _idents("Chromanticore")
    assert ("keyword_soup", "you", "") in _idents("Urborg Scavengers")
    assert "keyword_soup" not in _keys("Sword of Vengeance")
    assert "keyword_soup" not in _keys("Lightwalker")


def test_keyword_soup_same_true_scoped_to_granting_site():
    """Roshan, Hidden Magister's "The same is true" sentence extends an
    Assassin SUBTYPE grant (CR 205.1b/205.3m) — his only keyword grant is
    menace. The same-true anchor must read the granting UNIT's own text,
    never the whole kept oracle (rules-lawyer-adjudicated blocking, batch
    13; parity-verified — all 22 banked live members still fire)."""
    assert "keyword_soup" not in _keys("Roshan, Hidden Magister")


# ── Batch 13: §D kept-mirror ports ───────────────────────────────────────────


def test_island_matters_mirror():
    """CR 702.14: the pinned ISLAND_MATTERS_REGEX fires (Dandân); an
    islandwalk BEARER (Segovian Leviathan — island_MAKERS material)
    never fires the matters lane."""
    assert ("island_matters", "you", "") in _idents("Dandân")
    assert "island_matters" not in _keys("Segovian Leviathan")
    # RETRACTION (adjudicated b13): Zhou Yu IS present in phase card-data
    # v0.9.0 and fires the mirror — the implement-time "absent entirely /
    # genuinely phase-only" claim was a false provenance lookup.
    assert ("island_matters", "you", "") in _idents("Zhou Yu, Chief Commander")


def test_poison_matters_mirror_scope_opponents():
    """CR 122 + 704.5c: the "poison counter" reference mirror fires scope
    "opponents" — INCLUDING poison-givers that spell it out (Caress of
    Phyrexia, Vraska — live behavior, ported byte-identically); a
    reminder-only Infect bearer (Glistener Elf) fires only the ported
    poison_makers."""
    assert ("poison_matters", "opponents", "") in _idents("Caress of Phyrexia")
    assert ("poison_matters", "opponents", "") in _idents("Vraska, Betrayal's Sting")
    gks = _keys("Glistener Elf")
    assert "poison_matters" not in gks
    assert "poison_makers" in gks


def test_suspend_matters_mirror_breadth_and_boundary():
    """CR 702.62: the mirror deliberately fires bearers (un-parenthesized
    "Suspend 4—{1}{U}" survives stripping — Ancestral Vision, Jhoira),
    time-counter engines (As Foretold), Vanishing (Aven Riftwatcher) and
    Impending (Overlord of the Mistmoors) — breadth intended; Time Warp
    never fires. Clockspinning's "suspended card" doesn't match the mirror's
    \\bsuspend\\b, but its target's time-counter predicate (CR 702.62b) is
    the lane's structural read — see
    ``test_a_time_counter_reference_is_suspend_matters``."""
    for name in (
        "Ancestral Vision",
        "As Foretold",
        "Jhoira of the Ghitu",
        "Aven Riftwatcher",
        "Overlord of the Mistmoors",
    ):
        assert ("suspend_matters", "you", "") in _idents(name), name
    assert "suspend_matters" not in _keys("Time Warp")


def test_keyword_tribe_subject_carrying_mirror():
    """CR 109.3 + 702: the byte-identical _detect_keyword_tribe producer
    re-runs per-clause, emitting the capitalized keyword SUBJECT (the
    (key, scope, subject) triple is LOAD-BEARING): Sephara → Flying, Fynn
    → Deathtouch (cross-lane: also poison_matters), Isperia → Flying via
    the tutor pattern; a SUBTYPE tribe (Goblin King) and anti-tribe
    removal with no qualifier (Whirlwind) never fire."""
    assert ("keyword_tribe", "you", "Flying") in _idents("Sephara, Sky's Blade")
    fyn = _idents("Fynn, the Fangbearer")
    assert ("keyword_tribe", "you", "Deathtouch") in fyn
    assert ("poison_matters", "opponents", "") in fyn
    assert ("keyword_tribe", "you", "Flying") in _idents("Isperia the Inscrutable")
    assert "keyword_tribe" not in _keys("Goblin King")
    assert "keyword_tribe" not in _keys("Whirlwind")


# ── Batch 14: the first structural-remainder batch ───────────────────────────


def _confidences(name: str, key: str) -> set[str]:
    sigs = extract_crosswalk_signals(_tree(name), keywords=_kw(name))
    return {s.confidence for s in sigs if s.key == key}


def test_type_matters_mirror_subjects_are_load_bearing():
    """CR 205.3 / 109.3: the four byte-identical kept producers emit the
    vocab-validated SUBJECT — Magda's "Other Dwarves you control"
    (IGNORECASE is load-bearing), Kaalia's _TRIBE_LIST_RE hand-drop,
    Lovisa's _MULTI_TRIBE_HEAD_RE three-tribe anthem."""
    assert ("type_matters", "you", "Dwarf") in _idents("Magda, Brazen Outlaw")
    kaalia = _idents("Kaalia of the Vast")
    for sub in ("Angel", "Demon", "Dragon"):
        assert ("type_matters", "you", sub) in kaalia, sub
    lovisa = _idents("Lovisa Coldeyes")
    for sub in ("Barbarian", "Warrior", "Berserker"):
        assert ("type_matters", "you", sub) in lovisa, sub


def test_type_matters_structural_count_and_token_cross_open():
    """Krenko fires Goblin HIGH via the typed count operand
    (Ref→ObjectCount filter, the structural arm) AND the token cross-open
    (a LOW that dedupes under the HIGH ident). ADR-0038 W4: Krenko's own
    Goblin-token engine is ALSO a go-wide creature payoff
    (``structural_token_maker_type_subjects`` → ``_type_matters_go_wide``),
    so its OTHER own-type-line class tribe (Warrior — CLASS_TRIBES) now
    surfaces too, LOW, matching legacy's own cross-open (CR 205.3)."""
    idents = _idents("Krenko, Mob Boss")
    assert ("type_matters", "you", "Goblin") in idents
    assert ("type_matters", "you", "Warrior") in idents
    assert _confidences("Krenko, Mob Boss", "type_matters") == {"high", "low"}


def test_type_matters_nested_trigger_static_def_arm_b():
    """ADR-0038 W4: Gempalm Sorcerer's "When you cycle this card, Wizard
    creatures gain flying until end of turn." nests its Typed(Wizard)
    ``affected`` filter on a static-ability DEF buried inside the
    TRIGGER's own ``GenericEffect.static_abilities`` — the decorated
    concept's node anchor is the leaf ``AddKeyword`` modification, which
    carries no filter field at all. ``structural_type_subjects`` now walks
    :func:`iter_static_defs` (cycle-safe deep descent) instead of a bare
    ``unit.origin == "static"`` gate, so this HIGH structural Arm-B read
    fires (CR 205.3)."""
    idents = _idents("Gempalm Sorcerer")
    assert ("type_matters", "you", "Wizard") in idents
    assert _confidences("Gempalm Sorcerer", "type_matters") == {"high"}


def test_type_matters_go_wide_static_def_pump_any_origin():
    """ADR-0038 W4: Balmor, Battlemage Captain's "Whenever you cast an
    instant or sorcery spell, creatures you control get +1/+0 and gain
    trample until end of turn." is a TRIGGER-conferred team anthem (a
    pump + grant_keyword static DEF nested in the trigger's own effect,
    not a top-level continuous ability) over the GENERIC creature filter.
    ``_type_matters_go_wide`` reads it via :func:`iter_static_defs`
    (origin-agnostic, unlike ``_creatures_matter``'s own
    ``unit.statics``-only scan, which stays narrower since
    ``creatures_matter`` is Stage-4 RESIDUAL) — Balmor's own class tribe
    (Wizard — CLASS_TRIBES) now surfaces LOW alongside its unconditional
    race tribe (Bird — TRIBAL_SUBTYPES). CR 205.3/613.4."""
    idents = _idents("Balmor, Battlemage Captain")
    assert ("type_matters", "you", "Bird") in idents
    assert ("type_matters", "you", "Wizard") in idents
    assert _confidences("Balmor, Battlemage Captain", "type_matters") == {"low"}


def test_type_matters_go_wide_token_maker_cross_open_doomed_traveler():
    """ADR-0038 W4: Doomed Traveler's "When ~ dies, create a 1/1 white
    Spirit creature token." makes a Spirit token — a creature-type token
    MAKER (:func:`structural_token_maker_type_subjects`) is itself a
    go-wide creature payoff (mirrors legacy ``_signals_ir``'s line ~11394
    "token-maker -> creatures_matter" cross-open, CR 111.2/205.3), so
    Doomed Traveler's own class tribe (Soldier — CLASS_TRIBES) now
    surfaces LOW alongside its token-profile membership (Spirit)."""
    idents = _idents("Doomed Traveler")
    assert ("type_matters", "you", "Soldier") in idents
    assert ("type_matters", "you", "Spirit") in idents
    assert _confidences("Doomed Traveler", "type_matters") == {"low"}


def test_type_matters_gates_no_subject_no_signal():
    """A generic anthem (Glorious Anthem) captures no subject; a Food-token
    maker's profile is NON_CREATURE_TOKEN-denied (Gilded Goose never mints
    a Food subject — CR 111.10 / 205.3g; its Bird membership row is the
    separate own-subtype arm)."""
    assert "type_matters" not in _keys("Glorious Anthem")
    goose = _idents("Gilded Goose")
    assert ("type_matters", "you", "Food") not in goose
    assert ("type_matters", "you", "Bird") in goose


def test_type_matters_cost_scan_sacrifice_a_tribe():
    """ADR-0038 W5: Goblin Grenade's "As an additional cost to cast this
    spell, sacrifice a Goblin." carries its subtype on the ``Sacrifice``
    COST node's own ``target`` filter — a cost-shaped node ``unit.costs``
    now scans the SAME way as ``unit.effects`` (CR 601.2h / 701.21).
    HIGH confidence (a subject-carrying structural read, not the LOW
    go-wide membership floor)."""
    idents = _idents("Goblin Grenade")
    assert ("type_matters", "you", "Goblin") in idents
    assert _confidences("Goblin Grenade", "type_matters") == {"high"}


def test_type_matters_go_wide_combat_keyword_exert():
    """ADR-0038 W5: Ahn-Crop Crasher's "You may exert this creature as it
    attacks..." carries no board-state Typed filter at all (its target
    can't block THIS turn, scope any) — neither the count-operand nor the
    static-def go-wide arms can reach it. The printed Exert keyword (CR
    701.43) is the only anchor, mirroring legacy's ``_IR_KEYWORD_MAP``
    combat-keyword block (which routes exert straight to
    ``attack_matters``): Ahn-Crop Crasher's own class tribe (Warrior)
    surfaces LOW alongside its unconditional race tribe (Minotaur)."""
    idents = _idents("Ahn-Crop Crasher")
    assert ("type_matters", "you", "Minotaur") in idents
    assert ("type_matters", "you", "Warrior") in idents
    assert _confidences("Ahn-Crop Crasher", "type_matters") == {"low"}


def test_type_matters_go_wide_combat_keyword_bushido():
    """ADR-0038 W5: Sokenzan Spellblade's printed Bushido keyword (CR
    702.45) opens the SAME combat-keyword go-wide tell as exert — its
    class tribes (Samurai/Shaman — one of which rides TRIBAL_SUBTYPES'
    unconditional race-tribe arm, the other CLASS_TRIBES' go-wide gate)
    surface alongside its own race tribe (Ogre)."""
    idents = _idents("Sokenzan Spellblade")
    assert ("type_matters", "you", "Ogre") in idents
    assert ("type_matters", "you", "Samurai") in idents
    assert ("type_matters", "you", "Shaman") in idents


def test_type_matters_go_wide_rampage_shed_not_ported():
    """ADR-0038 W5: Elvish Berserker's Rampage 1 ("...it gets +1/+1... for
    each creature blocking it") is a DELIBERATE shed, not a gap — legacy's
    go-wide firing for this class traces to old-IR's ``_board_count_
    markers``/``_is_generic_board_filter`` (project.py), which forces
    controller "you" on ANY own-board count operand REGARDLESS of
    restricting properties (its own docstring: "controller you/unspecified
    passes"), so a creatures-BLOCKING-it count (``BlockingSource``,
    controller=None in the REAL phase substrate) is wrongly treated as a
    "creatures you control" care. This is the SAME "bare 'creature'
    mention count, not a structural cares-about read" floor
    ``_creatures_matter``'s own docstring already adjudicates as
    live_only, NOT ported, for the identical reason (CR 702.23/604.3).
    Elvish Berserker's own RACE tribe (Elf, TRIBAL_SUBTYPES) still
    surfaces unconditionally; its CLASS tribe (Berserker) must NOT."""
    idents = _idents("Elvish Berserker")
    assert ("type_matters", "you", "Elf") in idents
    assert ("type_matters", "you", "Berserker") not in idents


def test_type_matters_static_def_modification_count_operand_or_subtypes():
    """ADR-0038 W5: Bearded Axe's "Equipped creature gets +1/+1 for each
    Dwarf, Equipment, and/or Vehicle you control." carries its ``Or``-of-
    subtypes filter on the leaf ``AddDynamicPower`` MODIFICATION's own
    ``value`` field, not the static-def's ``affected`` (the generic
    "equipped creature" anchor, CR 301.5c) — ``structural_type_subjects``
    now scans each static-def's ``modifications`` list with the SAME
    ``count_operand_filter`` read the top-level effect scan uses."""
    idents = _idents("Bearded Axe")
    assert ("type_matters", "you", "Dwarf") in idents
    assert _confidences("Bearded Axe", "type_matters") == {"high"}


def test_type_matters_nested_grant_ability_definition_target():
    """ADR-0038 W5: Wolfhunter's Quiver's second granted ability ("{T}: ~
    deals 3 damage to target Werewolf creature.") carries its subtype on
    the GRANTED ability's OWN ``target`` field, buried inside
    ``GrantAbility.definition.effect`` — the static-def's own ``affected``
    stays the generic "equipped creature" anchor (CR 301.5c) and the
    top-level ``modifications`` list carries no filter of its own.
    ``structural_type_subjects`` reads it via :func:`effect_filter` over
    each ``iter_typed_nodes``-reached ``GrantAbility`` node's
    ``definition.effect`` (the SAME idiom
    :func:`has_structural_power_tap_engine` already uses)."""
    idents = _idents("Wolfhunter's Quiver")
    assert ("type_matters", "you", "Werewolf") in idents
    assert _confidences("Wolfhunter's Quiver", "type_matters") == {"high"}


def test_type_matters_modify_cost_spell_filter_multi_tribe():
    """ADR-0038 W5: The Destined Warrior's "Cleric, Rogue, Warrior, and
    Wizard spells you cast cost {1} less to cast." carries its FOUR-tribe
    ``Or`` list on the ``ModifyCost`` static mode's own ``spell_filter``
    (:func:`modify_cost_spell_filter` — the SAME shared reader
    ``_typed_spellcast``'s static arm already uses), not on ``affected``
    (a bare Card-type filter with no subtype — CR 601.2f)."""
    idents = _idents("The Destined Warrior")
    for sub in ("Cleric", "Rogue", "Warrior", "Wizard"):
        assert ("type_matters", "you", sub) in idents, sub


def test_type_matters_ref_count_filter_multiply_wrapped():
    """ADR-0038 W5: Hamlet Vanguard's "This creature enters with two +1/+1
    counters on it for each other nontoken Human you control." carries its
    Human subtype on a ``PutCounter`` whose ``count`` is ``Multiply(
    factor=2, inner=Ref(ObjectCount(filter=Typed(Subtype:Human))))`` — the
    bare ``Ref`` tag check in ``count_operand_filter`` never unwraps the
    "twice that many" scalar; ``structural_type_subjects`` now also tries
    :func:`ref_count_filter` (a strict superset). HIGH confidence (a
    subject-carrying structural read)."""
    idents = _idents("Hamlet Vanguard")
    assert ("type_matters", "you", "Human") in idents
    assert _confidences("Hamlet Vanguard", "type_matters") == {"high"}


def test_removal_destroy_and_damage_arms():
    """CR 701.8a: single-target destroy (Hero's Downfall) and burn (Flame
    Slash) of a permanent fire, and so does "any target" burn (Lightning Bolt,
    CR 115.4 — a creature, planeswalker or battle among them); the mass forms
    (Wrath of God — DestroyAll, CR 115.10) and player-only burn (Guttersnipe's
    "each opponent" — CR 120.3a, the player only loses life) never fire."""
    assert ("removal", "you", "") in _idents("Hero's Downfall")
    assert ("removal", "you", "") in _idents("Flame Slash")
    assert ("removal", "you", "") in _idents("Lightning Bolt")
    assert "removal" not in _keys("Wrath of God")
    assert "direct_damage" in _keys("Guttersnipe")
    assert "removal" not in _keys("Guttersnipe")


@pytest.mark.parametrize(
    "name",
    [
        # task #86: the granted-ability body descent
        # (iter_nested_granted_effect_concepts) — a Destroy/DealDamage
        # reachable inside a static's GrantAbility/GrantStaticAbility/
        # GrantTrigger modification body, none of which the flat per-unit
        # effect_concepts walk ever surfaced as its own top-level concept
        # (CR 113.3/605/611). Every card here targets a creature ONLY
        # (never a player), so none of them also join direct_damage.
        "Arc Spitter",  # Equip-granted "{1}: ~ deals 1 damage to target creature..."
        "Lavamancer's Skill",  # Enchant-granted damage ability
        "Pathway Arrows",  # Equip-granted damage ability
        "Shuriken",  # Equip-granted damage ability
        "Tyrant's Familiar",  # Lieutenant-granted attack trigger (GrantTrigger)
        "Showstopper",  # until-end-of-turn dies-trigger grant (GrantTrigger)
    ],
)
def test_removal_granted_ability_body_descent(name):
    assert ("removal", "you", "") in _idents(name)
    assert "direct_damage" not in _keys(name)


def test_removal_answer_types_granted_ability_body_descent():
    """task #86: :func:`~mtg_utils._analysis.lanes.
    _removal_answer_types` (the 10 type-scoped preset predicates' shared
    source) stays in lockstep with :func:`_removal`'s own granted-ability
    third arm — a card that gains ``removal`` membership from the descent
    must also answer its permanent type, or a "creature removal" preset
    view would silently miss it even though the bare ``removal`` lane
    fires."""
    from mtg_utils._analysis.lanes import _removal_answer_types

    assert _removal_answer_types(_tree("Arc Spitter")) == {"Creature"}
    assert _removal_answer_types(_tree("Tyrant's Familiar")) == {"Creature"}


def test_iter_nested_granted_bodies_shared_descent():
    """task #86: the generalized shared descent
    (:func:`~mtg_utils._card_ir.crosswalk.iter_nested_granted_bodies`)
    dispatches ONE deep walk to two kinds of granted body — ``"trigger"``
    for a ``GrantTrigger``'s own trigger def (Tyrant's Familiar's
    Lieutenant grant), ``"ability"`` for a bare ``GrantAbility``'s own
    ``definition`` (Arc Spitter's Equip grant). :func:`iter_nested_trigger_
    defs` (the W1/W2b precedent) is now a thin filter over it that still
    excludes the ``"ability"`` bodies — unchanged behavior, just one fewer
    independent tag-scan in the module."""
    from mtg_utils._card_ir.crosswalk import (
        iter_nested_granted_bodies,
        iter_nested_granted_effect_concepts,
        iter_nested_trigger_defs,
        tag_of,
    )

    arc_spitter = _tree("Arc Spitter")
    static_unit = next(u for u in arc_spitter.units if u.origin == "static")
    kinds = {kind for kind, _body in iter_nested_granted_bodies(static_unit.node)}
    assert kinds == {"ability"}
    assert list(iter_nested_trigger_defs(static_unit.node)) == []
    granted = list(iter_nested_granted_effect_concepts(static_unit.node))
    assert len(granted) == 1
    assert tag_of(granted[0].node) == "DealDamage"

    tyrant = _tree("Tyrant's Familiar")
    static_unit = next(u for u in tyrant.units if u.origin == "static")
    kinds = {kind for kind, _body in iter_nested_granted_bodies(static_unit.node)}
    assert kinds == {"trigger"}
    assert len(list(iter_nested_trigger_defs(static_unit.node))) == 1
    granted = list(iter_nested_granted_effect_concepts(static_unit.node))
    assert any(tag_of(c.node) == "DealDamage" for c in granted)


def test_tutor_kept_mirror_only():
    """CR 701.23a: the pinned "search your library for" mirror fires
    Demonic Tutor; Bribery searches an OPPONENT's library ("your library"
    absent — and the v0.9.0 ``target_player`` node pins the structural
    boundary too) and never fires."""
    assert ("tutor", "you", "") in _idents("Demonic Tutor")
    assert "tutor" not in _keys("Bribery")


def test_proliferate_matters_four_producers_and_boundaries():
    """CR 701.34a + 702.184a: the station keyword row (Adagia — a station
    card ACCRUES charge counters), the divinity/indestructible mirror
    (Myojin), the charge/experience mirror (Ezuri Claw), and the LOW
    remove-counter-cost mirror (Migloz — LOW asserted) fire; a Proliferate
    KEYWORD bearer is the ported proliferate_makers DOER and must not fire
    matters (Atraxa), and a "whenever you proliferate" payoff fires matters
    beside its own proliferate (Ezuri, Stalker of Spheres — the two keys are
    the payoff and the doer)."""
    assert ("proliferate_matters", "you", "") in _idents("Adagia, Windswept Bastion")
    assert ("proliferate_matters", "you", "") in _idents("Myojin of Cleansing Fire")
    assert ("proliferate_matters", "you", "") in _idents("Ezuri, Claw of Progress")
    assert _confidences("Migloz, Maze Crusher", "proliferate_matters") == {"low"}
    atraxa = _keys("Atraxa, Praetors' Voice")
    assert "proliferate_matters" not in atraxa
    assert "proliferate_makers" in atraxa
    ezuri = _keys("Ezuri, Stalker of Spheres")
    assert "proliferate_matters" in ezuri
    assert "proliferate_makers" in ezuri


def test_untap_engine_structural_and_mirror_arms():
    """CR 701.26b: the scope-All mass untap (Early Harvest — probed
    verbatim), the typed multi-target subject (Candelabra "Untap X target
    lands"; Snap "Untap up to two lands" — a LIVE member, polarity from the
    banked pop), and the mirror (Seedborn Muse via "untap all", NOT an
    UntapsDuringEachOtherPlayersUntapStep static read) fire; the
    enchanted-creature untap (Crab Umbra) fires too since Phase B
    (2026-10-20): it untaps the one creature it enchants, the untap a {T}
    engine re-taps with (``removal_tutors._untaps_named_creature``)."""
    for name in ("Early Harvest", "Candelabra of Tawnos", "Snap", "Seedborn Muse"):
        assert ("untap_engine", "you", "") in _idents(name), name
    assert ("untap_engine", "you", "") in _idents("Crab Umbra")


def test_theft_makers_mirror_only_and_exchange_boundary():
    """CR DD9 (heist) + 613.1b: the steal-and-cast doers fire (Dazzling
    Sphinx's exile-until; Gríma's play-from-their-hand); a control EXCHANGE
    (Gilded Drake) is ported gain_control/control_exchange country and a
    regex non-match."""
    assert ("theft_makers", "opponents", "") in _idents("Dazzling Sphinx")
    assert ("theft_makers", "opponents", "") in _idents("Gríma, Saruman's Footman")
    assert "theft_makers" not in _keys("Gilded Drake")


def test_wants_theft_facade_reconciliation():
    """CR 800.4a: the gain_control cross-open (Abduction) and the don't-own
    arm (Thieving Amalgam — also restores the facade's LOW gain_control
    half) fire wants_theft LOW; plain removal (Hero's Downfall) never
    fires."""
    assert ("wants_theft", "opponents", "") in _idents("Abduction")
    amalgam = _idents("Thieving Amalgam")
    assert ("wants_theft", "opponents", "") in amalgam
    assert ("gain_control", "you", "") in amalgam
    assert "wants_theft" not in _keys("Hero's Downfall")
    assert _confidences("Thieving Amalgam", "wants_theft") == {"low"}


def test_wants_theft_from_a_dont_own_cost_reduction():
    """Gonti, Canny Acquisitor's "Spells you cast but don't own cost {1} less"
    is a theft payoff (CR 108.3 owner, 601.2f cost reduction): wants_theft
    HIGH (so read_deck_signals counts it among a Gonti commander's own idents),
    scope you, beside the cost_reduction read. The exile-and-cast
    engines with no don't-own line (Gonti, Lord of Luxury; Thief of Sanity)
    open no wants_theft."""
    idents = _idents("Gonti, Canny Acquisitor")
    assert ("wants_theft", "you", "") in idents
    assert ("cost_reduction", "you", "") in idents
    assert _confidences("Gonti, Canny Acquisitor", "wants_theft") == {"high"}
    assert "wants_theft" not in _keys("Gonti, Lord of Luxury")
    assert "wants_theft" not in _keys("Thief of Sanity")


def test_wants_cloning_membership_arms():
    """CR 707.1 / 704.5j / 603.6: a legendary-creature ENGINE (Koma's
    per-upkeep token engine) and a cmc>=5 self-ETB value (Gyruda) fire LOW;
    a non-creature (Glorious Anthem) and a vanilla legendary with no
    engine/ETB (Isamaru) never fire."""
    assert ("wants_cloning", "you", "") in _idents("Koma, Cosmos Serpent")
    assert ("wants_cloning", "you", "") in _idents("Gyruda, Doom of Depths")
    assert _confidences("Koma, Cosmos Serpent", "wants_cloning") == {"low"}
    assert "wants_cloning" not in _keys("Glorious Anthem")
    assert "wants_cloning" not in _keys("Isamaru, Hound of Konda")


def test_food_matters_three_arms_and_maker_boundary():
    """CR 111.10b: the sacrifice arm — cost role included, CR 701.21a a
    sacrifice cost is the controller's (Gyome; Gilded Goose's "{T},
    Sacrifice a Food: Add…" is a LIVE member, polarity from the banked
    pop), the Sacrificed-trigger arm (Experimental Confectioner) and the
    "Foods you control" marker arm (Honored Dreyleader) fire; a pure MAKER
    (Bake into a Pie — create-only) is food_makers' country."""
    for name in (
        "Gyome, Master Chef",
        "Gilded Goose",
        "Experimental Confectioner",
        "Honored Dreyleader",
    ):
        assert ("food_matters", "you", "") in _idents(name), name
    pie = _keys("Bake into a Pie")
    assert "food_matters" not in pie
    assert "food_makers" in pie


@pytest.mark.parametrize(
    "name",
    [
        "Erdwal Illuminator",  # an ``Investigated`` trigger
        "Five Hundred Year Diary",  # "for each Clue you control" (a count)
        "Merchant of Truth",  # "Clues you control have exalted" (a grant)
        "Briarbridge Patrol",  # "if you sacrificed three or more Clues"
        "Daring Sleuth // Bearer of Overwhelming Truths",  # "you sacrifice a Clue"
        "Tireless Tracker",  # "Whenever you sacrifice a Clue"
    ],
)
def test_clue_matters_is_a_clue_payoff(name):
    """CR 701.16a ("Investigate" means "Create a Clue token") / 111.10f: a card
    that pays off Clues — counts them, grants them, watches their sacrifice or
    the investigate action — fires clue_matters, read off its filters and
    trigger mode."""
    assert ("clue_matters", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name", ["Thraben Inspector", "Bygone Bishop", "Confirm Suspicions"]
)
def test_clue_maker_is_not_a_clue_payoff(name):
    """A card that only investigates is a Clue MAKER (clue_makers), never the
    payoff. No clue text, no fire (Hero's Downfall)."""
    keys = _keys(name)
    assert "clue_makers" in keys
    assert "clue_matters" not in keys
    assert "clue_matters" not in _keys("Hero's Downfall")


def test_effect_boost_duration_gate_and_firebreathing_veto():
    """CR 611.2c: the duration-scoped trick fires (Giant Growth —
    UntilEndOfTurn on the ability node, probed verbatim); the activated
    SELF-pump (Shivan Dragon — Pump{target: SelfRef}, ported self_pump's
    country), the duration-less static (Glorious Anthem) and the debuff
    (Ascendant Evincar — negative factor) never fire."""
    assert ("effect_boost", "you", "") in _idents("Giant Growth")
    assert "effect_boost" not in _keys("Shivan Dragon")
    assert "effect_boost" not in _keys("Glorious Anthem")
    assert "effect_boost" not in _keys("Ascendant Evincar")


def test_self_counter_grow_selfref_and_keyword_actions():
    """CR 122.1 + 701.46/701.37/702.104: the PutCounter{P1P1, SelfRef} arm
    (Scavenging Ooze) and the Monstrosity keyword-action node (Arbor
    Colossus) fire; the board-wide spread (Cathars' Crusade —
    PutCounterAll, ported counter_distribute's country) and a counter-less
    pump (Giant Growth) never fire."""
    assert ("self_counter_grow", "you", "") in _idents("Scavenging Ooze")
    assert ("self_counter_grow", "you", "") in _idents("Arbor Colossus")
    assert "self_counter_grow" not in _keys("Cathars' Crusade")
    assert "self_counter_grow" not in _keys("Giant Growth")


def test_self_counter_grow_reads_otherwise_branch():
    """phase v0.94.0 carries "put a +1/+1 counter on that creature if its
    power is less than Shelinda's power. Otherwise, put a +1/+1 counter on
    Shelinda" as a conditional whose ``else_ability`` holds the
    PutCounter{P1P1, SelfRef} — the effect chain never walks that branch, so
    the structural read does. CR 122.1. The near miss: Tribute to the World
    Tree's "Otherwise, put two +1/+1 counters on it" rides the same
    ``else_ability`` shape but grows the ENTERING creature, never itself."""
    assert ("self_counter_grow", "you", "") in _idents("Shelinda, Yevon Acolyte")
    assert "self_counter_grow" not in _keys("Tribute to the World Tree")


def test_flash_matters_opponent_turn_cast_payoff_mirror():
    """CR 702.8a, ADR-0034 branch B: the opponent-turn cast payoff fires
    (Faerie Tauntings; Alela's "first spell during each opponent's turn" —
    the form phase drops the qualifier on, the mirror's whole point); a
    flash-speed spell with no payoff (Snap) and a flash GRANTER (Teferi,
    Mage of Zhalfir — ported flash_makers' country) never fire."""
    assert ("flash_matters", "you", "") in _idents("Faerie Tauntings")
    assert ("flash_matters", "you", "") in _idents("Alela, Cunning Conqueror")
    assert "flash_matters" not in _keys("Snap")
    assert "flash_matters" not in _keys("Teferi, Mage of Zhalfir")


def test_activated_ability_cost_census():
    """CR 602.1: a tap-cost value engine (Prodigal Sorcerer), the Meloku
    cost-vocabulary parity pin ({1} + Return a land — ReturnToHand is
    deliberately NOT in the extra-cost exclusion set) and a generic-mana
    one-shot (Sensei's Top "{1}:") fire; a mana dork/rock (Llanowar
    Elves, Sol Ring, Azorius Signet — ramp-only effects) and a land
    (Bojuka Bog) never fire. Generator Servant is an adjudicated task #84
    SHED: its whole ability is a MANA ABILITY (CR 605.1a — no target,
    adds mana, not loyalty); the old membership fired only because
    pre-v0.23.0 phase parsed the "if that mana is spent on a creature
    spell, it gains haste" rider as a SEPARATE pseudo-effect — v0.23.0
    folds the rider into the Mana effect's own ``grants`` field, leaving
    the ramp-only drop the lane's dork boundary (Sol Ring's own class)
    always intended."""
    for name in (
        "Prodigal Sorcerer",
        "Meloku the Clouded Mirror",
        "Sensei's Divining Top",
    ):
        assert ("activated_ability", "you", "") in _idents(name), name
    for name in (
        "Llanowar Elves",
        "Sol Ring",
        "Azorius Signet",
        "Bojuka Bog",
        "Generator Servant",
    ):
        assert "activated_ability" not in _keys(name), name


def test_activated_ability_mana_ability_rider_never_fires():
    """CR 605.1a: an activated ability that could add mana (no target, not a
    loyalty ability, no card to or from a library) is a mana ability whatever
    else it does. Talisman of Dominance's "{T}: Add {U} or {B}. This artifact
    deals 1 damage to you." carries a damage rider outside the ramp-only drop
    set, yet it is a mana rock, never an activated-ability engine; Sol Ring and
    Llanowar Elves stay out as before."""
    for name in ("Talisman of Dominance", "Sol Ring", "Llanowar Elves"):
        assert "activated_ability" not in _keys(name), name


def test_mass_death_payoff_aggregate_head_only():
    """CR 700.4: the AGGREGATE "for each … died this turn" head fires
    (Gadrak, Grizzly Ghoul); the single-death morbid conditional (Skirsdag
    High Priest) and the cost reducer (Bone Picker) are plain death_matters
    country — no "for each / number of" head, no fire (checklist #4)."""
    assert ("mass_death_payoff", "you", "") in _idents("Gadrak, the Crown-Scourge")
    assert ("mass_death_payoff", "you", "") in _idents("Grizzly Ghoul")
    assert "mass_death_payoff" not in _keys("Skirsdag High Priest")
    assert "mass_death_payoff" not in _keys("Bone Picker")


def test_destroy_legendary_supertype_predicate():
    """CR 205.4 + 701.8a: the HasSupertype:Legendary target predicate fires
    (Bounty Agent, Hero's Demise — 5/5 exact live census); NotSupertype
    ("nonlegendary" — Cast Down) is the OPPOSITE and a bare destroy
    (Hero's Downfall) carries no predicate."""
    assert ("destroy_legendary", "any", "") in _idents("Bounty Agent")
    assert ("destroy_legendary", "any", "") in _idents("Hero's Demise")
    assert "destroy_legendary" not in _keys("Cast Down")
    assert "destroy_legendary" not in _keys("Hero's Downfall")


def test_opponent_exile_matters_reference_vs_doer():
    """CR 406.1, ADR-0034 split: the REFERENCES-their-exile payoff fires
    (Umbris — "for each card your opponents own in exile"); the
    graveyard-hate DOER (Bojuka Bog) is ported opponent_exile_makers."""
    assert ("opponent_exile_matters", "opponents", "") in _idents(
        "Umbris, Fear Manifest"
    )
    assert "opponent_exile_matters" not in _keys("Bojuka Bog")


def test_opponent_search_matters_trigger_modes():
    """CR 701.23/701.22/701.25: SearchedLibrary (Ob Nixilis), the
    PlayerPerformedAction composite NAMING the search (River Song) and
    Shuffled (Psychic Surgery) fire when opponent-scoped; the YOU-scoped
    scry/surveil composite (Matoya) is §R(c)'s country — cross-lane."""
    assert ("opponent_search_matters", "opponents", "") in _idents(
        "Ob Nixilis, Unshackled"
    )
    assert ("opponent_search_matters", "opponents", "") in _idents("River Song")
    assert ("opponent_search_matters", "opponents", "") in _idents("Psychic Surgery")
    matoya = _keys("Matoya, Archon Elder")
    assert "opponent_search_matters" not in matoya
    assert "scry_surveil_matters" in matoya


def test_color_hoser_mirror_and_direct_structural_carrier():
    """CR 105.2: the modal counter/destroy hoser (Blue Elemental Blast —
    direct HasColor carrier + mirror) and the non{color} debuff mirror arm
    (Ascendant Evincar) fire, and so does the two-color disjunction
    (Deathmark — an Or-of-colors, read through its members since Phase D,
    ``removal_tutors.hoses_a_color``); no color word, no fire (Swords to
    Plowshares)."""
    assert ("color_hoser", "you", "") in _idents("Blue Elemental Blast")
    assert ("color_hoser", "you", "") in _idents("Ascendant Evincar")
    assert ("color_hoser", "you", "") in _idents("Deathmark")
    assert "color_hoser" not in _keys("Swords to Plowshares")


def test_coven_matters_ability_word_membership():
    """CR 207.2c: coven is an ability word — the word IS the anchor and
    BEARERS fire (Leinore, Augur of Autumn — membership IS the lane,
    checklist #4); no coven word, no fire (Glorious Anthem)."""
    assert ("coven_matters", "you", "") in _idents("Leinore, Autumn Sovereign")
    assert ("coven_matters", "you", "") in _idents("Augur of Autumn")
    assert "coven_matters" not in _keys("Glorious Anthem")


def test_crimes_matter_trigger_and_condition_anchor():
    """CR 700.13: the CommitCrime trigger mode (Gisa, Vadmir) and the
    condition-form anchor gated to no-trigger faces (Nimble Brigand, Oko
    the Ringleader — the [P20]-adjacent condition-kind hole, bucket-B
    regex-bridge) fire; targeting an opponent's creature without saying
    crime (Murder) never fires."""
    assert ("crimes_matter", "you", "") in _idents("Gisa, the Hellraiser")
    assert ("crimes_matter", "you", "") in _idents("Vadmir, New Blood")
    assert ("crimes_matter", "you", "") in _idents("Nimble Brigand")
    assert ("crimes_matter", "you", "") in _idents("Oko, the Ringleader")
    assert "crimes_matter" not in _keys("Murder")


def test_outlaw_matters_word_vs_typed_membership():
    """CR 700.12/700.12a: the word fires (Olivia; Laughing Jasper Flint —
    who also fires wants_theft via don't-own, cross-lane); an outlaw-TYPED
    tribal without the word (Anowon — Rogue lord) and a crime card with no
    outlaw word (Oko) never fire — the CR 700.12 membership direction the
    lane deliberately does not open."""
    assert ("outlaw_matters", "you", "") in _idents("Olivia, Opulent Outlaw")
    jasper = _idents("Laughing Jasper Flint")
    assert ("outlaw_matters", "you", "") in jasper
    assert ("wants_theft", "opponents", "") in jasper
    assert "outlaw_matters" not in _keys("Anowon, the Ruin Thief")
    assert "outlaw_matters" not in _keys("Oko, the Ringleader")


# ── Batch 14 §R: recall follow-ups on PORTED lanes ───────────────────────────


def test_opp_top_exile_change_zone_and_choose_chain_extensions():
    """§R(a) — CR 406.1: the exile-from-opponent-library head (Brainstealer
    Dragon, Stolen Strategy — ChangeZone→Exile + Typed{Opponent} +
    InZone:Library, probed verbatim) and the choose-from-their-zones chain
    (Covetous Urge — ChooseFromZone + sibling exile + CastFromZone) fire;
    graveyard hate (Bojuka Bog) never fires. Nassari, Dean of Expression
    was banked as the one logged add (hook: the same steal-and-cast
    contract); the shadow diff's DFC same-oid union shows live firing the
    joined "Uvilda // Nassari" record, so the arm lands the face as BOTH —
    this assertion pins the face-level firing either way."""
    assert ("opp_top_exile", "you", "") in _idents("Brainstealer Dragon")
    assert ("opp_top_exile", "you", "") in _idents("Stolen Strategy")
    assert ("opp_top_exile", "you", "") in _idents("Covetous Urge")
    assert "opp_top_exile" not in _keys("Bojuka Bog")
    assert ("opp_top_exile", "you", "") in _idents("Nassari, Dean of Expression")


def test_stax_census_cantcastfrom_and_block_modes():
    """§R(b) — CR 601.3 + 509.1b/509.1c + 701.23: CantCastFrom routes by
    ``who`` (Drannith Magistrate Opponents → stax ONLY; Grafdigger's Cage
    AllPlayers → BOTH); CantSearchLibrary routes by its OWN ``cause``
    (Stranglehold Opponents → stax; Mindlock Orb AllPlayers → symmetric
    ONLY, stax asserted absent); MustBlock / BlockRestriction ride the
    existing gates (Invasion Plans / Dense Canopy unscoped → symmetric;
    Spirespine's SelfRef + EnchantedBy rows and Air Bladder's EnchantedBy
    row open NEITHER lane)."""
    drannith = _idents("Drannith Magistrate")
    assert ("stax_taxes", "opponents", "") in drannith
    assert ("symmetric_stax", "each", "") not in drannith
    cage = _idents("Grafdigger's Cage")
    assert ("stax_taxes", "opponents", "") in cage
    assert ("symmetric_stax", "each", "") in cage
    orb = _idents("Mindlock Orb")
    assert ("symmetric_stax", "each", "") in orb
    assert ("stax_taxes", "opponents", "") not in orb
    assert ("stax_taxes", "opponents", "") in _idents("Stranglehold")
    assert ("symmetric_stax", "each", "") in _idents("Invasion Plans")
    assert ("symmetric_stax", "each", "") in _idents("Dense Canopy")
    for name in ("Spirespine", "Air Bladder"):
        ks = _keys(name)
        assert "stax_taxes" not in ks, name
        assert "symmetric_stax" not in ks, name


def test_scry_surveil_matters_composite_and_replacement_extensions():
    """§R(c) — CR 701.22a/701.25a + 614.1a: the you-scoped scry/surveil
    PlayerPerformedAction composite (Matoya, Planetarium of Wan Shi Tong)
    and the Scry-event replacements (Eligeth, Kenessos — the entire corpus
    census) fire; River Song routes to opponent_search_matters (composite
    names SearchedLibrary, valid_target Opponent) and the Proliferate
    composite (Ezuri, Stalker of Spheres) fires neither scry lane."""
    for name in (
        "Matoya, Archon Elder",
        "Planetarium of Wan Shi Tong",
        "Eligeth, Crossroads Augur",
        "Kenessos, Priest of Thassa",
    ):
        assert ("scry_surveil_matters", "you", "") in _idents(name), name
    river = _keys("River Song")
    assert "scry_surveil_matters" not in river
    assert "opponent_search_matters" in river
    ezuri = _keys("Ezuri, Stalker of Spheres")
    assert "scry_surveil_matters" not in ezuri
    assert "opponent_search_matters" not in ezuri


# ── Batch 15: the second structural-remainder batch ──────────────────────────


def test_airbend_and_earthbend_keyword_and_node_arms():
    """CR 701.65a/701.66a: the Airbend/Earthbend keyword rows (Aang,
    Airbending Master; Earthen Ally) and the RegisterBending node arm (Monk
    Gyatso's keyword-less "you may airbend" rides the keyword too, but the
    node arm covers the routing); Bitter Work is a dual-mechanic pin
    (earthbend_makers + exhaust_makers b13, NOT exhaust_matters). The
    keyword-gate: Avatar Aang's ElementalBend raw names "earthbend" but he
    carries no Earthbend keyword → routed earthbend_matters (the SOLE
    member), never earthbend_makers; Earthen Ally (keyword bearer) never
    fires matters."""
    assert ("airbend_makers", "you", "") in _idents("Aang, Airbending Master")
    assert ("airbend_makers", "you", "") in _idents("Monk Gyatso")
    assert ("airbend_makers", "you", "") in _idents("Avatar Aang")
    assert ("earthbend_makers", "you", "") in _idents("Earthen Ally")
    bitter = _keys("Bitter Work")
    assert "earthbend_makers" in bitter
    assert "exhaust_makers" in bitter
    assert "exhaust_matters" not in bitter
    aang = _idents("Avatar Aang")
    assert ("earthbend_matters", "you", "") in aang
    assert "earthbend_makers" not in _keys("Avatar Aang")
    assert "earthbend_matters" not in _keys("Earthen Ally")


def test_waterbend_split_and_double_fire_quirk():
    """CR 701.67a: keyword bearers fire waterbend_makers (Spirit Water
    Revival's additional-cast-cost form, Giant Koi, Katara); the UNgated
    node arm fires waterbend_matters for the cross-bend payoff (Avatar
    Aang) and the activated-cost doers whose primary effect phase dropped
    (Giant Koi — the live double-fire quirk, ported as-is + LOGGED).
    Polarity-from-pop pins: Katara's Waterbend ability projects clean
    (Draw) and fires NO matters arm — the 5-member set is exact, NOT "all
    activated-waterbend cards"; Spirit Water Revival's cast-cost form
    fires makers only."""
    for name in ("Spirit Water Revival", "Giant Koi", "Katara, Bending Prodigy"):
        assert ("waterbend_makers", "you", "") in _idents(name), name
    assert "waterbend_makers" not in _keys("Monk Gyatso")
    assert ("waterbend_matters", "you", "") in _idents("Avatar Aang")
    koi = _keys("Giant Koi")
    assert "waterbend_matters" in koi
    assert "waterbend_makers" in koi
    assert "waterbend_matters" not in _keys("Katara, Bending Prodigy")
    assert "waterbend_matters" not in _keys("Spirit Water Revival")


def test_firebending_mirror_keyword_split():
    """CR 702.189a (firebending is a TRIGGERED ability, unlike the other
    three bends): the kept word mirror partitions by Firebending-keyword
    presence — bearers (Fire Lord Azula, Avatar Aang) → makers; the
    keyword-less Fire-Nation reference tail (Sozin's Comet's grant, Iroh's
    counter-conditioned grant) → matters. The bending node arm must NOT
    route firebend (a naive route would double-fire past the mirror)."""
    assert ("firebending_makers", "you", "") in _idents("Fire Lord Azula")
    assert ("firebending_makers", "you", "") in _idents("Avatar Aang")
    assert "firebending_matters" not in _keys("Fire Lord Azula")
    assert ("firebending_matters", "you", "") in _idents("Sozin's Comet")
    assert ("firebending_matters", "you", "") in _idents("Iroh, Dragon of the West")
    assert "firebending_makers" not in _keys("Sozin's Comet")


def test_station_three_way_makers_split_and_matters_residue():
    """CR 702.184a/702.184c: one guard mirror, 3-way makers split — the
    Station keyword (Lumen-Class Frigate), the Spacecraft/Planet subtype
    (typed ``tree.card_subtypes``, same card), or the charge arm (Drill Too
    Deep) → station_makers; a bare Spacecraft reference (Tractor Beam's
    enchant, Focus Fire's count) → station_matters. Tapestry Warden is the
    DOCUMENTED live gap (the plural verb "stations" dodges ``\\bstation\\b``;
    CR 702.184c's own Example names it — a candidate widen via phase's
    CrewContribution node, pinned negative today, parity-first)."""
    assert ("station_makers", "you", "") in _idents("Lumen-Class Frigate")
    assert ("station_makers", "you", "") in _idents("Drill Too Deep")
    assert "station_matters" not in _keys("Lumen-Class Frigate")
    assert ("station_matters", "you", "") in _idents("Tractor Beam")
    assert ("station_matters", "you", "") in _idents("Focus Fire")
    warden = _keys("Tapestry Warden")
    assert "station_makers" not in warden
    assert "station_matters" not in warden


def test_evasion_self_keyword_and_mirror_arms():
    """CR 702.111 menace / 702.36 fear / 702.13 intimidate / 702.118 skulk
    / 702.31 horsemanship / 702.28 shadow + 509.1b: the keyword rows
    (Accursed Spirit's Intimidate) and the flat kept mirror (Aether
    Figment's "can't be blocked", no evasion keyword) fire; flying is
    DELIBERATELY soft evasion and never fires (Serra Angel)."""
    assert ("evasion_self", "you", "intimidate") in _idents("Accursed Spirit")
    assert ("evasion_self", "you", "unblockable") in _idents("Aether Figment")
    assert "evasion_self" not in _keys("Serra Angel")


def test_cant_block_grant_structural_and_gates():
    """CR 509.1b + 101.2: the CantBlock static-def arm fires the targeted
    grant (Blindblast — ParentTarget), the conditional team form (Barrage
    of Boulders) and the symmetric table static (Bedlam — do NOT scope-gate
    to opponent-only); the SELF-drawback (Arco-Flagellant — SelfRef
    affected), the forced-attack lane (Fumiko) and the pacify shape
    (Pacifism — split CantAttack+CantBlock over the same enchanted subject,
    single-target removal not evasion) never fire."""
    for name in ("Blindblast", "Barrage of Boulders", "Bedlam"):
        assert ("cant_block_grant", "you", "") in _idents(name), name
    assert "cant_block_grant" not in _keys("Arco-Flagellant")
    assert "cant_block_grant" not in _keys("Fumiko the Lowblood")
    assert "cant_block_grant" not in _keys("Pacifism")


def test_a_typed_cant_block_is_not_read_again_by_its_words():
    """Hobble and Kirtar's Desire: "Enchanted creature can't attack" beside a "can't
    block" that holds under a condition is Pacifism's shape, an answer to one creature.
    The typed read leaves it out, and the scan of the words does not let it in again.
    With the "can't attack" gone, what is left is a creature that can't block."""

    def _cant_attack_gone(rec: dict) -> None:
        (cant_block,) = (d for d in rec["static_abilities"] if d["mode"] == "CantBlock")
        assert len(rec["static_abilities"]) == 2
        rec["static_abilities"] = [cant_block]

    for name in ("Hobble", "Kirtar's Desire"):
        assert "cant_block_grant" not in {s.key for s in test_signals(name)}, name
        alone = _idents_as_typed(name, _cant_attack_gone)
        assert ("cant_block_grant", "you", "") in alone, name


def test_global_ability_grant_quoted_gates():
    """CR 113.3 / 604.3 / 613.1f: a QUOTED ability granted to your creature
    board fires scope "any" (Cryptolith Rite, Battery Bearer); a bare
    keyword anthem has no quote and never fires (Archetype of Imagination);
    a single-permanent GrantTrigger nested in a trigger's execute chain is
    not a top-level board grant (Mathas). Cursed Wombat pins the task #84
    YOUR-PERMANENTS arm: v0.23.0 fixed its affected filter from the
    nonsense ``[Creature, Subtype:Permanent]`` to the honest bare
    ``[Permanent]`` + controller You ("Permanents you control have '…'"),
    and a whole-own-board quoted grant is a board grant a fortiori —
    corpus-exhaustive sole carrier of the shape at the bump census."""
    assert ("global_ability_grant", "any", "") in _idents("Cryptolith Rite")
    assert ("global_ability_grant", "any", "") in _idents("Battery Bearer")
    assert ("global_ability_grant", "any", "") in _idents("Cursed Wombat")
    assert "global_ability_grant" not in _keys("Archetype of Imagination")
    assert "global_ability_grant" not in _keys("Mathas, Fiend Seeker")


def test_opponent_counter_grant_direction_and_kind_gates():
    """CR 122.1 / 122.1d: a detrimental counter on an OPPONENT's permanent
    fires (Mathas — bounty; Freeze in Place — the "tap … and put a stun
    counter on IT" pronoun-loss recovery via the same-unit co-tap join); a
    beneficial +1/+1 placed to enable your own removal is the WRONG
    direction (Hunter of Eyeblights); a SELF-stun drawback has no opp
    recipient and no co-tap (Pugnacious Hammerskull)."""
    assert ("opponent_counter_grant", "opponents", "") in _idents(
        "Mathas, Fiend Seeker"
    )
    assert ("opponent_counter_grant", "opponents", "") in _idents("Freeze in Place")
    assert "opponent_counter_grant" not in _keys("Hunter of Eyeblights")
    assert "opponent_counter_grant" not in _keys("Pugnacious Hammerskull")


def test_conditional_self_protection_gates():
    """CR 702.11 hexproof / 702.12 indestructible / 702.16 protection /
    702.18 shroud / 702.21 ward: a CONDITIONED static granting a protective
    keyword to ITSELF fires (Dragonlord Ojutai — Not(SourceIsTapped);
    Fleecemane Lion — SourceIsMonstrous); intrinsic printed hexproof rides
    the keyword array, never a conditioned grant (Sigarda)."""
    assert ("conditional_self_protection", "you", "") in _idents("Dragonlord Ojutai")
    assert ("conditional_self_protection", "you", "") in _idents("Fleecemane Lion")
    assert "conditional_self_protection" not in _keys("Sigarda, Host of Herons")


def test_sacrifice_protection_kept_mirror():
    """CR 701.21a (the 20260619 CR maps Sacrifice → 701.21 — the live
    t2b5-B comment's 701.16 is STALE) + 101.2: the two literal phrases fire
    (Sigarda, Tajuru Preserver — phase parses both as Unimplemented, [P42]);
    a stax attack-tax never contains either (Ghostly Prison)."""
    assert ("sacrifice_protection", "you", "") in _idents("Sigarda, Host of Herons")
    assert ("sacrifice_protection", "you", "") in _idents("Tajuru Preserver")
    assert "sacrifice_protection" not in _keys("Ghostly Prison")


def test_life_payment_insurance_cost_census_and_marker():
    """CR 119.4: a repeatable "Pay N life:" ACTIVATION cost fires — the
    structural PayLife cost leaf (Adanto Vanguard; Arco-Flagellant, the
    historical marker case, now also structural in v0.9.0 — the internal
    arm shift inside an unchanged union is the expected divergence); a
    one-shot cast cost (Toxic Deluge) and effect-side life loss (Sign in
    Blood) never fire either arm."""
    assert ("life_payment_insurance", "you", "") in _idents("Adanto Vanguard")
    assert ("life_payment_insurance", "you", "") in _idents("Arco-Flagellant")
    assert "life_payment_insurance" not in _keys("Toxic Deluge")
    assert "life_payment_insurance" not in _keys("Sign in Blood")


def test_speed_maker_payoff_boundary():
    """CR 702.179a (Start Your Engines! initializes speed = MAKER) vs
    702.178a (Max Speed functions only AT speed 4 = PAYOFF): the dual-
    keyword bearers fire BOTH lanes (Mendicant Core, Far Fortune); the
    keyword-less speed-CHANGER fires makers only via the ChangeSpeed doer
    (Spikeshell Harrier — the doer NEVER feeds matters); a Vehicle with no
    speed text fires neither (Smuggler's Copter)."""
    for name in ("Mendicant Core, Guidelight", "Far Fortune, End Boss"):
        keys = _keys(name)
        assert "speed_makers" in keys, name
        assert "speed_matters" in keys, name
    spike = _keys("Spikeshell Harrier")
    assert "speed_makers" in spike
    assert "speed_matters" not in spike
    assert ("speed_matters", "you", "") in _idents("Vnwxt, Verbose Host")
    assert "speed_makers" not in _keys("Smuggler's Copter")


def test_exhaust_matters_trigger_mode_and_raw_anchor():
    """CR 702.177a/702.177b: the KeywordAbilityActivated{Exhaust} trigger
    mode (Sala, Deck Boss), the delayed-trigger-inside-activated payoff
    (Pit Automaton — phase Unimplemented, [P44], the raw anchor) and the
    permission static (Elvish Refueler — fires BOTH lanes: makers via the
    b13 keyword row, matters via the anchor) fire; a card merely CARRYING
    "Exhaust — {cost}:" uses the keyword and rides exhaust_makers only
    (Bitter Work — the sibling b13 lane must show zero change)."""
    assert ("exhaust_matters", "you", "") in _idents("Sala, Deck Boss")
    assert ("exhaust_matters", "you", "") in _idents("Pit Automaton")
    refueler = _keys("Elvish Refueler")
    assert "exhaust_matters" in refueler
    assert "exhaust_makers" in refueler
    bitter = _keys("Bitter Work")
    assert "exhaust_matters" not in bitter
    assert "exhaust_makers" in bitter


def test_saddle_matters_keyword_and_typed_arms():
    """CR 702.171a: one lane, no maker/matters split — the Saddle keyword
    (The Gitrog, Ravenous Ride — also a SaddledSource property carrier) and
    the keyword-less BecomeSaddled granter (Kolodin) fire; Crew alone never
    fires (Smuggler's Copter — Vehicles are not Mounts)."""
    assert ("saddle_matters", "you", "") in _idents("The Gitrog, Ravenous Ride")
    assert ("saddle_matters", "you", "") in _idents("Kolodin, Triumph Caster")
    assert "saddle_matters" not in _keys("Smuggler's Copter")


def test_suspect_matters_state_route_and_verb_boundary():
    """CR 701.60a/701.60b (suspected is a DESIGNATION, not an ability): the
    pure "suspected"-STATE reference fires matters — Agency Coroner (the
    swallowed rider, [P43], via the face marker) and Airtight Alibi (the
    Unsuspect/CantBecomeSuspected carrier); Nelly Borca's raw carries BOTH
    forms and the verb wins → routed MAKER (polarity-from-pop pin; the
    ported b4 suspect_makers lane must show zero change)."""
    assert ("suspect_matters", "you", "") in _idents("Agency Coroner")
    assert ("suspect_matters", "you", "") in _idents("Airtight Alibi")
    nelly = _keys("Nelly Borca, Impulsive Accuser")
    assert "suspect_matters" not in nelly
    assert "suspect_makers" in nelly


def test_suspect_makers_dropped_rider_synthesis():
    """CR 701.60a — Case of the Stashed Skeleton's "create a 2/1 black
    Skeleton creature token and suspect it" rider: phase emits NO residue
    node for the "suspect it" action at all (only the Token effect
    survives), so re-decoration (ADR-0038) can't reach it and
    ``tree_synthesis._arm_suspect_makers`` fills the gap — emitting the
    REAL "suspect" concept (ADR-0037/0038), read by the SAME typed
    ``effect_concepts("suspect")`` arm Nelly Borca's first-class Suspect
    effect uses, no marker special-case in the lane."""
    assert "suspect_makers" in _keys("Case of the Stashed Skeleton")


def test_void_warp_makers_mirror_and_void_payoff_boundary():
    """CR 702.185a (Warp) + 207.2c (void is an ABILITY WORD — no rules
    meaning, no phase keyword): the three mirror arms fire — the keyword
    bearer (Starfield Vocalist "Warp {1}{U}"), the granter (Tannuk "have
    warp {2}{R}"), and the em-dash + graveyard self-cast forms (Timeline
    Culler "Warp—{B}" / "using its warp ability"); the Void PAYOFF
    (Alpharael — "a spell was warped this turn") belongs to the skip-sweep
    void_warp_matters lane and never fires makers."""
    assert ("void_warp_makers", "you", "") in _idents("Starfield Vocalist")
    assert ("void_warp_makers", "you", "") in _idents("Tannuk, Steadfast Second")
    assert ("void_warp_makers", "you", "") in _idents("Timeline Culler")
    assert "void_warp_makers" not in _keys("Alpharael, Stonechosen")


# ── Batch 16: THE FINAL structural batch — porting phase complete ────────────


def test_ability_copy_mirror_and_spell_copy_boundary():
    """CR 707.10 ("A copy of an ability is itself an ability") + 113.2b: the
    byte-identical kept mirror fires the ability-copiers (Strionic Resonator)
    and the whole-suite importers ("has all activated abilities of" —
    Necrotic Ooze); a SPELL copier (Twincast — the CopySpell/StackSpell shape
    that made the structural arm over-fire 90%) never fires here (it rides
    spell_copy_makers). The stale live "CR 706.10" cite is corrected — 706 is
    now die-rolling."""
    assert ("ability_copy", "you", "") in _idents("Strionic Resonator")
    assert ("ability_copy", "you", "") in _idents("Necrotic Ooze")
    twin = _keys("Twincast")
    assert "ability_copy" not in twin
    assert "spell_copy_makers" in twin


def test_ability_strip_payoff_counter_join_and_vetoes():
    """CR 613.1f (ability-removing effects, layer 6) + 122.1b (keyword
    counters): one ability unit joins a RemoveAllAbilities modification with a
    counter-placement concept — Abigale rides PutCounter, Hellcat rides the
    ChangeZone ``enter_with_counters`` field (the parity trap: NO PutCounter
    node on the record; the SequentialSibling chain is ONE unit). Retched
    Wretch's counter ref is the trigger CONDITION (no placement — pop False);
    Turn to Frog carries the SetPower/SetToughness shrinker veto shape."""
    assert ("ability_strip_payoff", "you", "") in _idents(
        "Abigale, Eloquent First-Year"
    )
    assert ("ability_strip_payoff", "you", "") in _idents("Hellcat, Undying Vigilante")
    assert "ability_strip_payoff" not in _keys("Retched Wretch")
    assert "ability_strip_payoff" not in _keys("Turn to Frog")


def test_arcane_matters_word_mirror():
    """CR 205.3k (Arcane is a SPELL type) + 702.47a (Splice onto Arcane): the
    flat ``\\barcane\\b`` word mirror fires the payoff (Tallowisp) and the
    Splice spells (Glacial Ray); a Spirit payoff with no "arcane" token never
    fires (Geist-Honored Monk). The v0.9.0 ``{"Subtype": "Arcane"}`` filter
    is a LOGGED widen candidate — the word mirror is the parity home."""
    assert ("arcane_matters", "you", "") in _idents("Tallowisp")
    assert ("arcane_matters", "you", "") in _idents("Glacial Ray")
    assert "arcane_matters" not in _keys("Geist-Honored Monk")


def test_celebration_matters_word_mirror():
    """CR 207.2c — celebration is an ABILITY WORD (no rules meaning, no
    structured phase node — probed: Ash carries "Celebration —" only in
    strings), so the word mirror is the only home. Ash, Party Crasher and
    Raging Battle Mouse fire; an Adventure payoff never does (Edgewall
    Innkeeper)."""
    assert ("celebration_matters", "you", "") in _idents("Ash, Party Crasher")
    assert ("celebration_matters", "you", "") in _idents("Raging Battle Mouse")
    assert "celebration_matters" not in _keys("Edgewall Innkeeper")


def test_cmdzone_ability_condition_zone_read():
    """CR 113.6 (abilities usually function on the battlefield; command-zone
    abilities are stated exceptions) + 207.2c (eminence is an ability word) +
    903.6: a recursive SourceInZone('Command') condition-tree read fires the
    trigger form (Oloro) and the Eminence static (The Ur-Dragon — v0.9.0
    structures the Or[Command, Battlefield] condition). Command Beacon's
    EFFECT moves the commander FROM the zone — no zone condition, pop False.
    (The stale live "113.6k" cite is now the multi-zone trigger rule.)"""
    assert ("cmdzone_ability", "you", "") in _idents("Oloro, Ageless Ascetic")
    assert ("cmdzone_ability", "you", "") in _idents("The Ur-Dragon")
    assert "cmdzone_ability" not in _keys("Command Beacon")


def test_exalted_keyword_and_textual_arms_emit_voltron_pair():
    """CR 702.83a/702.83b + 506.5 ("attacks alone"): the Scryfall keyword row
    emits BOTH exalted_lone_attacker AND voltron_matters (the live tuple —
    an exalted commander suits up a lone attacker); the kept mirror fires
    the "attacks alone" payoffs (Sovereigns of Lost Alara). Soulbond alone
    never fires (Silverblade Paladin)."""
    rafiq = _idents("Rafiq of the Many")
    assert ("exalted_lone_attacker", "you", "") in rafiq
    assert ("voltron_matters", "you", "") in rafiq
    assert ("exalted_lone_attacker", "you", "") in _idents("Sovereigns of Lost Alara")
    assert "exalted_lone_attacker" not in _keys("Silverblade Paladin")


def test_flip_self_structural_closes_wording_gap():
    """CR 710.1/710.2 (flip cards): the flip_self lane reads the typed
    ``Unimplemented{name=='flip'}`` node phase parses every creature-flip to
    (ADR-0036 mirror fold). Fires the Kamigawa flip fronts (Nezumi
    Graverobber, Bushi Tenderfoot) AND uniformly closes the old
    ``\\bflip this creature\\b`` mirror's wording gap — Akki Lavarunner
    ("flip it") now fires where the text anchor missed it."""
    assert ("flip_self", "you", "") in _idents("Nezumi Graverobber")
    assert ("flip_self", "you", "") in _idents("Bushi Tenderfoot")
    # Gap closed: the structural read is a superset of the "flip this
    # creature" mirror (Akki's "flip it" wording defeated the text anchor).
    assert ("flip_self", "you", "") in _idents("Akki Lavarunner")


def test_free_creature_payoff_etb_gate():
    """CR 601.2f-h + 118.7 (a cost reduced to nothing is {0} — cast with no
    mana spent): an etb-event trigger with a ManaSpentCondition anywhere in
    the condition tree fires (Satoru — Or[Not(WasCast), ManaSpentCondition]);
    the CAST-trigger punisher is the opposite lane and never fires (Lavinia).
    The stale live "CR 712" cite is now Double-Faced Cards."""
    assert ("free_creature_payoff", "you", "") in _idents("Satoru, the Infiltrator")
    assert "free_creature_payoff" not in _keys("Lavinia, Azorius Renegade")


def test_free_spell_storm_selfref_scaler_shapes():
    """CR 601.2f/118.7: a SelfRef ModifyCost{Reduce} static whose
    dynamic_count is the cast-this-turn shape fires — the ObjectCount-with-
    Another form (Thrasta) and the this-turn SpellsCast{Controller} form
    (Demilich); an opponent-cast scaler is excluded by the same gate
    (Delightful Discovery — pop False)."""
    assert ("free_spell_storm", "you", "") in _idents("Thrasta, Tempest's Roar")
    assert ("free_spell_storm", "you", "") in _idents("Demilich")
    assert "free_spell_storm" not in _keys("Delightful Discovery")


def test_island_makers_word_mirror_and_matters_boundary():
    """CR 702.14b/702.14c (islandwalk is an evasion ability): Tier-1
    (ADR-0036/0037 fold — the ``ISLAND_MAKERS_REGEX`` mirror is deleted)
    fires bearers (Thada Adel — the Scryfall keyword-field arm), granters
    (Lord of Atlantis — a structural ``AddKeyword`` read, no more Scryfall-
    array gap) and neutralizers (Mystic Decree — ``RemoveKeyword``). The
    Zhou Yu attack-restriction PAYOFF is the sibling island_matters lane
    (ported b13, zero drift) — makers stays out."""
    assert ("island_makers", "you", "") in _idents("Lord of Atlantis")
    assert ("island_makers", "you", "") in _idents("Thada Adel, Acquisitor")
    assert ("island_makers", "you", "") in _idents("Mystic Decree")
    zhou = _keys("Zhou Yu, Chief Commander")
    assert "island_makers" not in zhou
    assert "island_matters" in zhou


def test_island_makers_token_maker_structural_recovery():
    """A STRUCTURAL recovery over the deleted mirror: Chasm Skulker and
    Coral Barrier make islandwalk TOKENS (the token profile's own keyword
    list carries the ``{"Landwalk": "Island"}`` variant) — the mirror never
    saw a token's nested keyword list."""
    assert ("island_makers", "you", "") in _idents("Chasm Skulker")
    assert ("island_makers", "you", "") in _idents("Coral Barrier")


def test_island_makers_adjudicated_over_fires_shed():
    """Four mirror over-fires shed (bare REFERENCES to islandwalk
    creatures, not bearers/granters/makers): the evasion-DENIAL idiom
    (Gosta Dirk, Undertow — the sibling evasion_denial lane's territory), a
    removal spell targeting islandwalk creatures (Merfolk Assassin), and a
    symmetric-protection reference (Island Sanctuary)."""
    assert "island_makers" not in _keys("Gosta Dirk")
    assert "island_makers" not in _keys("Undertow")
    assert "island_makers" not in _keys("Merfolk Assassin")
    assert "island_makers" not in _keys("Island Sanctuary")


def test_keyword_soup_makers_context_and_count():
    """CR 122.1b (the evergreen keyword inventory) + 613.1f: the
    membership-gated mirror — team-grant context AND >= 5 distinct evergreen
    keyword words over the whole kept text — fires Odric and the cross-modal
    Akroma's Will (whose per-ability structural count never reaches 5); the
    single-creature ABSORBER (Cairn Wanderer — keyword_soup, a different
    lane) never fires makers. LOW confidence, membership block."""
    assert ("keyword_soup_makers", "you", "") in _idents("Odric, Lunarch Marshal")
    assert ("keyword_soup_makers", "you", "") in _idents("Akroma's Will")
    assert "keyword_soup_makers" not in _keys("Cairn Wanderer")


def test_meld_pair_raw_oracle_and_subject():
    """CR 701.42a/701.42b (meld pairs) + 712.1: the ONE raw-oracle mirror —
    reminder text is load-bearing: the back piece carries only "(Melds with
    X.)", which reminder-stripping would lose. Subject = THIS card's name
    (signal_keys.MELD_PAIR ∈ SUBJECT_KEYS serves the one partner). The meld
    RESULT names no partner and never fires (Brisela)."""
    assert ("meld_pair", "you", "Gisela, the Broken Blade") in _idents(
        "Gisela, the Broken Blade"
    )
    assert ("meld_pair", "you", "Bruna, the Fading Light") in _idents(
        "Bruna, the Fading Light"
    )
    assert ("meld_pair", "you", "Hanweir Garrison") in _idents("Hanweir Garrison")
    assert "meld_pair" not in _keys("Brisela, Voice of Nightmares")


def test_named_counter_misc_three_arms_and_cost_role_gate():
    """CR 122.1 (counters are individuated by NAME): (1) the closed-12-kind
    effect arm (Tetzimoc — PutCounter ck='prey'); (2) the predicate
    else-branch catch-all ("with a fuse counter" — Bomb Squad; niche≠skip);
    (3) the cost-role arm (Mazemind Tome — its page PutCounter rides the
    activation COST (EffectCost), so the effect arm skips it and the
    structural cost-subtree scan is the home; ADR-0036 mirror fold). 'time'
    owns suspend/vanishing (CR 702.62 family) and stays out (Deep-Sea
    Kraken)."""
    assert ("named_counter_misc", "you", "") in _idents("Tetzimoc, Primal Death")
    assert ("named_counter_misc", "you", "") in _idents("Mazemind Tome")
    assert ("named_counter_misc", "you", "") in _idents("Bomb Squad")
    assert "named_counter_misc" not in _keys("Deep-Sea Kraken")


def test_noncombat_damage_payoff_word_mirror():
    """CR 510.1a/510.2 (combat damage is assigned in the combat damage step —
    everything else is noncombat) + 702.19a (the CR's literal term witness):
    the byte-identical word mirror fires the doubler (Solphim), the reflector
    (Boros Reckoner) and the Unknown-mode "deals exactly" family (Ghyrson
    Starn — mirror-only home); a COMBAT-damage payoff never fires (Cold-Eyed
    Selkie). The v0.9.0 combat_scope=='NoncombatOnly' read is a LOGGED widen
    candidate. (Stale live "510.1c" corrected — that is lethal-assignment
    ordering.)"""
    assert ("noncombat_damage_payoff", "you", "") in _idents("Solphim, Mayhem Dominus")
    assert ("noncombat_damage_payoff", "you", "") in _idents("Boros Reckoner")
    assert ("noncombat_damage_payoff", "you", "") in _idents(
        "Ghyrson Starn, Kelermorph"
    )
    assert "noncombat_damage_payoff" not in _keys("Cold-Eyed Selkie")


def test_nonhuman_attackers_subject_gate():
    """CR 508.3 + 205.3m: an attacks-trigger whose subject filter carries the
    Non:Subtype:Human predicate with controller you (Winota's
    ``Typed[Creature, {Non: {Subtype: Human}}]``); a plain attack trigger
    without the Non-Human subject stays out (Hanweir Garrison — reused as
    §12's positive AND this lane's negative)."""
    assert ("nonhuman_attackers", "you", "") in _idents("Winota, Joiner of Forces")
    assert "nonhuman_attackers" not in _keys("Hanweir Garrison")


def test_one_punch_numeric_membership_gate():
    """CR 903.10a (21 commander damage) + 702.90a infect / 702.4a-b double
    strike (the amplifiers the serve credits): the field-numeric membership
    gate — creature, Fixed power >= 8, power >= 2x mana value, and a REAL
    printed cost (phase NoCost backs never enter). Phyrexian Dreadnought
    12/12 mv 1 and Death's Shadow 13/13 mv 1 fire; Emrakul 15/15 mv 15 wins
    by size, not amplification (ratio gate). LOW confidence, membership
    block."""
    assert ("one_punch", "you", "") in _idents("Phyrexian Dreadnought")
    assert ("one_punch", "you", "") in _idents("Death's Shadow")
    assert "one_punch" not in _keys("Emrakul, the Aeons Torn")


def test_per_target_payoff_mirror():
    """CR 601.2c (targets are locked at announce) + 601.2f: the kept mirror
    fires Hinata's YOUR-side per-target reduction (the corpus population is
    exactly one card); a plain self-side reducer with no per-target scaler
    never fires (Goblin Anarchomancer). Phase degrades the "for each target"
    discriminator to an empty ObjectCount — the [P49] description-screen
    recovery is Stage-3."""
    assert ("per_target_payoff", "you", "") in _idents("Hinata, Dawn-Crowned")
    assert "per_target_payoff" not in _keys("Goblin Anarchomancer")


def test_power_tap_engine_structural_and_conferred_arms():
    """CR 602.1 ("[Cost]: [Effect.]"): STRUCTURAL — an Activated tap-cost
    unit whose effect scales an ``amount``/``count`` operand off a self
    ``Power`` ref (Marwyn's ``{T}: Add {G} equal to ~'s power``), or the SAME
    shape nested inside a granted ability's ``GrantAbility.definition`` (the
    conferred/DFC-back form, Predatory Urge). One-shot power-scaling with NO
    activation cost never fires (Soul's Majesty). Also a NET RECALL
    IMPROVEMENT (ADR-0036/0037 fold) over the retired ``_POWER_TAP_
    CONFERRED_RX`` mirror: Surestrike Trident's granted "{T}, Unattach
    Surestrike Trident: This creature deals damage equal to its power..." —
    the mirror's ``\\{t\\}:`` anchor required the colon immediately after
    "{T}", missing the "{T}, Unattach ...:" cost-chain phrasing — now fires
    via the structural ``GrantAbility.definition`` walk."""
    assert ("power_tap_engine", "you", "") in _idents("Marwyn, the Nurturer")
    assert ("power_tap_engine", "you", "") in _idents("Predatory Urge")
    assert ("power_tap_engine", "you", "") in _idents("Surestrike Trident")
    assert "power_tap_engine" not in _keys("Soul's Majesty")


def test_starting_life_matters_marker_rederivation():
    """CR 103.4/103.4c (starting life totals): the verbatim ``\\bstarting
    life total\\b`` marker re-derivation fires the compare payoff (Angel of
    Destiny) and the halving effect (Torgaar); the PHRASE, not the concept —
    "your life total becomes 7" stays out (Elderscale Wurm, the old broad
    regex's over-fire)."""
    assert ("starting_life_matters", "you", "") in _idents("Angel of Destiny")
    assert ("starting_life_matters", "you", "") in _idents("Torgaar, Famine Incarnate")
    assert "starting_life_matters" not in _keys("Elderscale Wurm")


def test_toughness_combat_structural_and_value_residue():
    """CR 510.1a (the assign-equal-to-POWER default the Doran statics
    override; the stale live "510.1c" is lethal-assignment ordering) +
    613.4c + 604.3: the AssignDamageFromToughness modification fires the
    redirect half (Doran; Assault Formation — the multi-ability face); a
    Toughness-typed Ref quantity in an effect amount fires the value half
    (Angelic Chorus); AssignNoCombatDamage is NOT a from-toughness hit
    (Master of Cruelties — pop False)."""
    assert ("toughness_combat", "you", "") in _idents("Doran, the Siege Tower")
    assert ("toughness_combat", "you", "") in _idents("Angelic Chorus")
    assert ("toughness_combat", "you", "") in _idents("Assault Formation")
    assert "toughness_combat" not in _keys("Master of Cruelties")


def test_another_players_toughness_is_no_toughness_payoff():
    """Noxious Gearhulk gains life equal to the toughness of the creature it
    destroyed (its ruling: "the toughness of the creature as it last existed on
    the battlefield"), a target nobody restricts to you: no toughness of yours
    pays off. The value-residue arm stays out too (the typed ref is read)."""
    assert "toughness_combat" not in _keys("Noxious Gearhulk")
    assert ("lifegain_makers", "you", "") in _idents("Noxious Gearhulk")


@pytest.mark.parametrize(
    "name",
    [
        "Shape Stealer",
        "Eldrazi Mimic",
        "Exuberant Wolfbear",
        "Halfdane",
        "Ambassador Blorpityblorpboop",  # base toughness alone, set to a sum
    ],
)
def test_toughness_combat_base_pt_copy_is_not_a_value_read(name):
    """CR 613.4b: "base power and toughness become equal to <X>'s power and
    toughness" is a layer-7b P/T copy, not toughness read as a value — the
    v0.94.0 Oracle wording ("become equal to", was "change … to") must not
    trip the residue mirror's ``equal to … toughness`` arm. A lone "base
    toughness become equal to …" (Ambassador Blorpityblorpboop) is the same
    7b set."""
    assert "toughness_combat" not in _keys(name)


def test_typed_anthem_multi_structural_and_color_gate():
    """CR 205.3m (creature types) + 613.4c + 105.2a (colors are NOT
    subtypes): a pump modification over a Creature filter naming >= 2
    subtypes fires — the Or-of-Typed disjunction (Lovisa — v0.9.0 structures
    what the old projection dropped) and the flat 2-subtype form (Brenard's
    Food-or-Golem); a color-only disjunction never fires (Glistening
    Deluge), nor does a keyword GRANT with no pump (Paladin Danse)."""
    assert ("typed_anthem_multi", "you", "") in _idents("Lovisa Coldeyes")
    assert ("typed_anthem_multi", "you", "") in _idents("Brenard, Ginger Sculptor")
    assert "typed_anthem_multi" not in _keys("Glistening Deluge")
    assert "typed_anthem_multi" not in _keys("Paladin Danse, Steel Maverick")


# ── Stage-2 closeout sweep: the 23 skip-lane dispositions ────────────────────


def test_attractions_matter_mirror_and_membership_floor():
    """CR 718 (Attraction cards) / 701.51 (Open an Attraction) / 702.159
    (Visit): the byte-identical kept mirror fires the openers ("Lifetime"
    Pass Holder; Coming Attraction — the word survives outside the reminder
    parens); an Attraction permanent ITSELF (Balloon Stand — visit nodes,
    reminder-stripped oracle never says "attraction") is membership and
    must NOT fire (gate #4); a plain artifact stays out."""
    assert ("attractions_matter", "you", "") in _idents('"Lifetime" Pass Holder')
    assert ("attractions_matter", "you", "") in _idents("Coming Attraction")
    assert "attractions_matter" not in _keys("Balloon Stand")
    assert "attractions_matter" not in _keys("Sol Ring")


def test_draft_spellbook_mirror_paper_and_alchemy_arms():
    """CR 905.1c/905.2b (Conspiracy draft) + DD5 (Spellbook — conjure/draft):
    the kept mirror fires the paper draft-matters card (Cogwork Librarian
    "draft a card") and the Alchemy spellbook card (Bind to Secrecy); a
    plain draw spell never fires (Divination)."""
    assert ("draft_spellbook", "you", "") in _idents("Cogwork Librarian")
    assert ("draft_spellbook", "you", "") in _idents("Bind to Secrecy")
    assert "draft_spellbook" not in _keys("Divination")


def test_each_mode_player_structural_constraint_node():
    """CR 700.2d (the same-target default these cards override): the
    ``DifferentTargetPlayers`` modal-constraint node — set-equal to the
    live 8 — fires Vindictive Lich and Shadrix Silverquill; a plain modal
    with no per-mode player constraint never fires (Cryptic Command)."""
    assert ("each_mode_player", "each", "") in _idents("Vindictive Lich")
    assert ("each_mode_player", "each", "") in _idents("Shadrix Silverquill")
    assert "each_mode_player" not in _keys("Cryptic Command")


def test_free_plot_single_card_mirror():
    """CR 702.170 (Plot): the single-card kept mirror (Fblthp, Lost on the
    Range — phase drops both plot clauses, parse-gap logged); a plain plot
    card (Aloe Alchemist — "Plot {1}{G}" keyword line only) never fires."""
    assert ("free_plot", "you", "") in _idents("Fblthp, Lost on the Range")
    assert "free_plot" not in _keys("Aloe Alchemist")


def test_legend_rule_off_structural_and_mirror_residue():
    """CR 704.5j (the legend rule): the ``LegendRuleDoesntApply`` static mode
    fires the unbounded form (Mirror Gallery) AND the bounded form v0.9.0
    now structures (Cadric — the stale "bounded is DROPPED" β note); the
    Yamazaki family rides the byte-identical mirror residue (phase keeps
    only their +2/+2 static); a legendary REFERENCE never fires
    (Blackblade Reforged)."""
    assert ("legend_rule_off", "you", "") in _idents("Mirror Gallery")
    assert ("legend_rule_off", "you", "") in _idents("Cadric, Soul Kindler")
    assert ("legend_rule_off", "you", "") in _idents("Brothers Yamazaki")
    assert "legend_rule_off" not in _keys("Blackblade Reforged")


def test_lessons_matter_filter_read_mirror_and_learn_floor():
    """CR 701.48 (Learn names the Lesson subtype): the {"Subtype": "Lesson"}
    filter read fires the cost-reducer (Uncle Iroh) and the state-check
    (Aang, A Lot to Learn); Twenty Lessons rides the word-mirror residue.
    Membership floor (gate #4): a Learn DOER (Field Trip — "Lesson" only in
    stripped reminder text) and a Lesson CARD whose oracle never says
    "lesson" (Environmental Sciences) must NOT fire."""
    assert ("lessons_matter", "you", "") in _idents("Uncle Iroh")
    assert ("lessons_matter", "you", "") in _idents("Aang, A Lot to Learn")
    assert ("lessons_matter", "you", "") in _idents("Twenty Lessons")
    assert "lessons_matter" not in _keys("Field Trip")
    assert "lessons_matter" not in _keys("Environmental Sciences")


def test_lose_unless_hand_etb_self_lose_join():
    """CR 104.3e (an effect may state that a player loses the game): the
    corpus-unique join — a self-etb trigger whose unit carries a
    Controller-recipient ``lose_game`` — fires Phage the Untouchable only.
    The end-step delayed self-lose (Final Fortune) and the opponent-lose
    activation (Door to Nothingness) never fire."""
    assert ("lose_unless_hand", "you", "") in _idents("Phage the Untouchable")
    assert "lose_unless_hand" not in _keys("Final Fortune")
    assert "lose_unless_hand" not in _keys("Door to Nothingness")


def test_miracle_grant_addkeyword_walk_and_intrinsic_floor():
    """CR 702.94 (Miracle): the AddKeyword{Miracle} mod-walk fires the
    structural granter (Lorehold, the Historian); Aminatou, Veil Piercer
    rides the byte-identical mirror residue (her grant folds). Membership
    floor (gate #4): an intrinsic Miracle BEARER (Bonfire of the Damned —
    "Miracle {cost}" keyword line) must NOT fire."""
    assert ("miracle_grant", "you", "") in _idents("Lorehold, the Historian")
    assert ("miracle_grant", "you", "") in _idents("Aminatou, Veil Piercer")
    assert "miracle_grant" not in _keys("Bonfire of the Damned")


def test_powerup_matters_scryfall_keyword_row():
    """CR 702.193 (Power-up — a one-time activated ability, cheaper the turn
    the permanent entered; the mapping row's "Unfinity acorn" rationale was
    FLAT WRONG): the sweep keyword-field row reads the caller-supplied
    Scryfall array (phase DROPS Power-up from Face.keywords — Extremis
    Elite probed), so the bearer and the payoff-granter (Wonder Man, who
    carries the keyword too) fire; a keyword-less creature never does."""
    assert ("powerup_matters", "you", "") in _idents("Extremis Elite")
    assert ("powerup_matters", "you", "") in _idents("Wonder Man, Hollywood Hero")
    assert "powerup_matters" not in _keys("Serra Angel")


def test_recast_etb_keyword_and_etb_bleed_arms():
    """CR 702.190 (Sneak — now a real CR keyword; the "no rules meaning" row
    note is STALE) + 118.9: arm (a) the Sneak Scryfall-keyword row fires
    Karai's Technique; arm (b) the structural etb-bleed join (an enters
    trigger + a discard/lose_life/sacrifice sibling whose text names "each
    opponent") fires Burglar Rat. The old ``\\bsneak\\b`` regex over-fire
    (Lightfoot Rogue) and a value etb (Wood Elves) never fire — the
    anti-goodstuff point of the lane."""
    assert ("recast_etb", "you", "") in _idents("Karai's Technique")
    assert ("recast_etb", "you", "") in _idents("Burglar Rat")
    assert "recast_etb" not in _keys("Lightfoot Rogue")
    assert "recast_etb" not in _keys("Wood Elves")


def test_secret_writedown_mirror_and_companion_reminder_floor():
    """CR 702.106a/b (hidden agenda — "secretly choose a card name") +
    400.11b/108.3 (cards from outside the game): the kept mirror fires the
    wish (Burning Wish), the secret choice (A Killer Among Us) and the
    real outside-the-game text (Karn, the Great Creator); a COMPANION's
    reminder-only "outside the game" is stripped before the scan and never
    fires (Lutri, the Spellchaser)."""
    assert ("secret_writedown", "you", "") in _idents("Burning Wish")
    assert ("secret_writedown", "you", "") in _idents("A Killer Among Us")
    assert ("secret_writedown", "you", "") in _idents("Karn, the Great Creator")
    assert "secret_writedown" not in _keys("Lutri, the Spellchaser")


def test_seek_matters_structural_effect_read():
    """DD3 (Seek — the game randomly chooses a matching card from your
    library; Arena-only is a LEGALITY property, not a skip — deck-forge
    serves historic_brawl): the ``Seek`` effect node fires Bounty of the
    Deep and Cabaretti Revels; a library SEARCH is a different node family
    and never fires (Demonic Tutor)."""
    assert ("seek_matters", "you", "") in _idents("Bounty of the Deep")
    assert ("seek_matters", "you", "") in _idents("Cabaretti Revels")
    assert "seek_matters" not in _keys("Demonic Tutor")


def test_snow_matters_structural_arms_mirror_and_membership_floor():
    """CR 205.4 (Snow is a real supertype — the live comment itself calls
    the old skip wrong): the HasSupertype:Snow filter-property read fires
    Abominable Treefolk, the ``YouControlSnowPermanentCountAtLeast``
    condition read fires Rimewind Taskmage, and the byte-identical
    ``\\bsnow\\b`` mirror (the producer) fires Skred. Membership floor
    (gate #4): a Snow-SUPERTYPE card itself (Boreal Druid — no "snow" in
    oracle) never fires off its type line."""
    assert ("snow_matters", "you", "") in _idents("Abominable Treefolk")
    assert ("snow_matters", "you", "") in _idents("Rimewind Taskmage")
    assert ("snow_matters", "you", "") in _idents("Skred")
    assert "snow_matters" not in _keys("Boreal Druid")


def test_stickers_matter_mirror_and_structural_corroboration():
    """CR 123 (Stickers) / 122.1 (ticket counters): the byte-identical
    STICKERS_MATTER_REGEX mirror (``\\{tk\\}|\\bstickers?\\b``) fires the
    sticker payoffs ("Name Sticker" Goblin), the {TK}+sticker engine (Tusk
    and Whiskers) and the PutSticker holder (Carnival Carnivore — also the
    typed corroboration arm's witness); a regular card never fires."""
    assert ("stickers_matter", "you", "") in _idents('"Name Sticker" Goblin')
    assert ("stickers_matter", "you", "") in _idents("Tusk and Whiskers")
    assert ("stickers_matter", "you", "") in _idents("Carnival Carnivore")
    assert "stickers_matter" not in _keys("Sol Ring")


def test_tap_down_blockers_single_card_mirror():
    """CR 509.1c (blocking-requirement evaluation): the single-card kept
    mirror fires Tromokratis ("can't be blocked unless all creatures
    defending player controls block it" — v0.9.0 keeps the clause only as
    Unrecognized condition TEXT on a 143-holder ``CantBeBlocked`` static,
    no fidelity gain available); a menace card (Davros) and a plain
    unblockable (Aether Figment) never fire."""
    assert ("tap_down_blockers", "you", "") in _idents("Tromokratis")
    assert "tap_down_blockers" not in _keys("Davros, Dalek Creator")
    assert "tap_down_blockers" not in _keys("Aether Figment")


def test_target_own_payoff_source_split_v40_holds():
    """CR 702.21a + 207.2c (heroic/valiant are ability words; the live
    "702.83" heroic cite is a miscite): a becomes_target trigger whose
    watched owner is you/any and whose ``valid_source`` is NOT
    opponent-restricted fires own-payoff (Heartfire Hero — source
    controller You; Loki — an "any"-owner watcher, ability-source You);
    the opponent-creature subject is scoped out (Willbreaker), the
    opponent-source redirect (Shapers' Sanctuary) must NOT double-fire
    here — the v40 fix holds — and paper Nadu's GRANTED trigger (no
    native BecomesTarget unit; live fires only the rebalanced A-Nadu)
    rides the targeting_matters mirror, never own-payoff — live parity,
    the spec's "+ Nadu (verify)" failing its own verify."""
    assert ("target_own_payoff", "you", "") in _idents("Heartfire Hero")
    assert ("target_own_payoff", "you", "") in _idents("Loki, God of Mischief")
    assert "target_own_payoff" not in _keys("Willbreaker")
    assert "target_own_payoff" not in _keys("Shapers' Sanctuary")
    nadu = _keys("Nadu, Winged Wisdom")
    assert "target_own_payoff" not in nadu
    assert "targeting_matters" in nadu


def test_target_redirect_opponent_source_branch():
    """CR 702.21a / 603.2: the same read's opponent-source branch — the
    trigger's own ``valid_source`` carries the Opponent controller
    (Shapers' Sanctuary / Battle Mammoth probed) — fires redirect; an
    unrestricted source (Heartfire Hero) stays own-payoff."""
    assert ("target_redirect", "you", "") in _idents("Shapers' Sanctuary")
    assert ("target_redirect", "you", "") in _idents("Battle Mammoth")
    assert "target_redirect" not in _keys("Heartfire Hero")


def test_targeting_matters_structural_any_and_residue_mirror():
    """CR 702.21a (the load-bearing becomes-target family rule): EVERY
    becomes_target trigger fires the broad scope-'any' lane (Willbreaker —
    opponent-subject counts too); a typed cast trigger on a spell that targets
    the card (heroic — Akroan Crusader) is its ``spell`` subject (ADR-0065:
    only a spell fires it); the byte-identical residue mirror covers the
    granted/quoted forms phase emits no native trigger for (Kira, Great
    Glass-Spinner); a targeted SPELL is not a targeting payoff (Murder)."""
    assert ("targeting_matters", "any", "") in _idents("Willbreaker")
    assert ("targeting_matters", "any", "spell") in _idents("Akroan Crusader")
    assert ("targeting_matters", "any", "") not in _idents("Akroan Crusader")
    assert ("targeting_matters", "any", "") in _idents("Kira, Great Glass-Spinner")
    assert "targeting_matters" not in _keys("Murder")


def test_theft_protection_counter_exec_gate_cuts_family_to_four():
    """CR 702.21a (Ward — the CR's own counter-when-targeted template): the
    OncePerTurn + BecomesTarget + Counter-execute join — native (Glyph
    Keeper) and via the GrantTrigger walk (Kira, Great Glass-Spinner) —
    lands exactly the live 4. The Counter-exec gate cuts the 19-card
    OncePerTurn+BecomesTarget family: Heartfire Hero (exec=PutCounter) and
    Loki, God of Mischief (exec=Draw) are the pinned negatives."""
    assert ("theft_protection", "you", "") in _idents("Glyph Keeper")
    assert ("theft_protection", "you", "") in _idents("Kira, Great Glass-Spinner")
    assert "theft_protection" not in _keys("Heartfire Hero")
    assert "theft_protection" not in _keys("Loki, God of Mischief")


def test_timing_control_mirror_scope_any():
    """CR 117.1a (timing permissions) + 307.5 ("only any time they could
    cast a sorcery"): the byte-identical kept mirror (scope "any") fires
    the symmetric lock (City of Solitude) and the opponent lock (Teferi,
    Time Raveler); a flash GRANT is the opposite direction and never fires
    (Vedalken Orrery). Phase still drops the cast-timing statics — the β
    note holds at v0.9.0."""
    assert ("timing_control", "any", "") in _idents("City of Solitude")
    assert ("timing_control", "any", "") in _idents("Teferi, Time Raveler")
    assert "timing_control" not in _keys("Vedalken Orrery")


def test_villainous_choice_mirror_and_doubler():
    """CR 701.55a-d (Face a Villainous Choice — resolves the live "CR
    701.x"): the kept mirror fires the chooser (Davros, Dalek Creator) and
    the doubler (The Valeyard — also the 1-holder
    ``GrantsExtraVillainousChoice`` corroboration witness); a generic
    "choose one" modal never fires (Cryptic Command)."""
    assert ("villainous_choice", "you", "") in _idents("Davros, Dalek Creator")
    assert ("villainous_choice", "you", "") in _idents("The Valeyard")
    assert "villainous_choice" not in _keys("Cryptic Command")


def test_void_warp_matters_mirror_and_makers_boundary():
    """CR 702.185 (Warp) + 207.2c (void is an ABILITY WORD — the stale skip
    the closeout flagged): the byte-identical VOID_WARP_MATTERS_REGEX
    mirror fires the Void payoffs (Alpharael, Stonechosen; Chorale of the
    Void); a Warp KEYWORD BEARER is the b15 makers arm only (Starfield
    Vocalist — the matters regex must not fire its keyword line)."""
    assert ("void_warp_matters", "you", "") in _idents("Alpharael, Stonechosen")
    assert ("void_warp_matters", "you", "") in _idents("Chorale of the Void")
    assert "void_warp_matters" not in _keys("Starfield Vocalist")


def test_voting_matters_trigger_event_and_effect_split():
    """CR 701.38 (Vote — fixes the mapping row's stale 701.32): the ``Vote``
    TRIGGER mode (readable today via the ``mode.lower()`` fall-through as
    trigger_event == "vote") fires the finish-voting payoffs — exactly the
    live 3 (Erestor, Grudge Keeper set-checked here); a Vote EFFECT node
    stays voting_makers (Expropriate — the trigger-vs-effect split keeps
    the ADR-0034 maker/matters partition exact)."""
    assert ("voting_matters", "each", "") in _idents("Erestor of the Council")
    assert ("voting_matters", "each", "") in _idents("Grudge Keeper")
    expro = _keys("Expropriate")
    assert "voting_matters" not in expro
    assert "voting_makers" in expro


# ── named_synergy ──────────────────────────────────────────────────────────────
# A typed ``Named`` reference to a permanent (``reads.named_permanent_refs``),
# read by the ``_named_synergy`` lane; the clauses phase parks or drops ride the
# ``named_synergy_parked_reference`` ledger row (test_bridge_ledger.py).


@pytest.mark.parametrize(
    "name",
    [
        "Brothers Yamazaki",  # "each other creature named Brothers Yamazaki"
        "Mishra, Claimed by Gix",  # a meld partner
        "Festering Newt",  # "if you control a creature named Bogbrew Witch"
        "Plague Rats",  # "the number of creatures named Plague Rats"
        "Crown of Empires",  # "artifacts named Scepter of Empires and …"
    ],
)
def test_named_synergy_reads_a_typed_named_permanent(name):
    from mtg_utils._analysis.lanes import _named_synergy

    assert any(s.key == "named_synergy" for s in _named_synergy(_tree(name)))
    assert ("named_synergy", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        "Squadron Hawk",  # "search your library for … cards named Squadron Hawk"
        "Accumulated Knowledge",  # "cards named … in all graveyards"
        "Oriss, Samite Guardian",  # grandeur: "Discard another card named …"
        "Ebondeath, Dracolich",  # "a creature not named Ebondeath"
        "Relentless Rats",  # a copy-limit swarm naming itself: copy_limit's
        "Seven Dwarves",
        # a name the card supplies itself: its own token, its own copy, a rename
        "Rite of the Raging Storm",  # "Creatures named Lightning Rager" (its token)
        "Wirefly Hive",  # "destroy all permanents named Wirefly" (its token)
        "Wedding Ring",  # an opponent's copy of it
        "Tenth District Hero",  # "becomes a legendary creature named Mileva"
    ],
)
def test_named_synergy_skips_cards_tutors_and_swarms(name):
    assert "named_synergy" not in _keys(name)


def test_named_synergy_parked_reference_is_bridged():
    """Sheltered Valley's "sacrifice each other permanent named Sheltered Valley"
    is a replacement phase parks whole (no typed Named node): the ledger row
    serves it."""
    from mtg_utils._analysis.lanes import _named_synergy

    assert not _named_synergy(_tree("Sheltered Valley"))
    assert ("named_synergy", "you", "") in _idents("Sheltered Valley")


# ── Stage-2 exit-gate follow-ups: 5 node-present routing gaps (ADR-0035) ──────
# Each closes a lane where phase parsed the data, the mirror captured a real
# node, but the crosswalk emitted nothing and no floor recovered it. Verified
# node-present + matching extract_signals_ir(include_membership=False) over the
# commander-legal corpus (no net over-fire; the full-lane count moved UP only).


def test_enchantments_matter_cast_trigger():
    """Gap 1: a TYPED "whenever you cast an enchantment spell, <payoff>" trigger
    (Argothian Enchantress, Enchantress's Presence). phase parses a ``cast_spell``
    trigger whose ``valid_card`` is Enchantment-typed + a Draw payoff body; the
    is-enchantment membership floor can't recover it (the body is a Draw). Routed
    off the watched-spell filter's core type (CR 603.2), with the subject
    ``cast``: it triggers as the spell becomes cast (CR 601.2i), never on an
    enchantment put onto the battlefield uncast."""
    for name in ("Argothian Enchantress", "Enchantress's Presence"):
        idents = _idents(name)
        assert ("enchantments_matter", "you", "cast") in idents
        assert ("enchantments_matter", "you", "") not in idents


@pytest.mark.parametrize(
    "name",
    [
        "Clinging Darkness",  # -4/-1 aura (negative power)
        "Chant of the Skifsang",  # -13/-0 aura
        "Animate Dead",  # -1/-0 aura (reanimation debuff rider)
    ],
)
def test_debuff_makers_static_negative_power_aura(name):
    """Gap 2: a static AURA negative-POWER pump — ``AddPower`` value < 0 on an
    EnchantedBy filter. The Pump-EFFECT arm reads Fixed power/toughness; a static
    mod carries a bare-int ``value``. Keyed on the power sign to mirror the live
    path. CR 613.4c."""
    assert ("debuff_makers", "any", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        "Barbed Battlegear",  # +4/-1 combat Equipment — buff, not a -1/-1 enabler
        "Boon of Emrakul",  # +3/-3 aura — positive power
    ],
)
def test_debuff_makers_excludes_positive_power_tradeoff(name):
    """Gap 2 guard: a +X/-Y combat Equipment/Aura has POSITIVE power (a buff whose
    toughness downside is a tradeoff, not a -1/-1 payoff). The live path keys off
    the power amount, so these stay out (checklist #6)."""
    assert "debuff_makers" not in _keys(name)


@pytest.mark.parametrize(
    "name",
    ["Champion of the Flame", "Auramancer's Guise"],
)
def test_scaling_pump_and_voltron_dynamic_attached_count(name):
    """Gap 3: a dynamic self-pump scaling on an attached-object count —
    ``AddDynamicPower`` = ``Multiply(factor, Ref(ObjectCount(AttachedToRecipient)))``
    ("+X/+X for each Aura/Equipment attached to it"). The Multiply scalar hid the
    Ref from the scaling read and the AttachedToRecipient filter from the voltron
    read; both now unwrap it. CR 107.3 / 301.5c."""
    idents = _idents(name)
    assert ("scaling_pump", "you", "") in idents
    assert ("voltron_matters", "you", "") in idents


@pytest.mark.parametrize(
    "name",
    [
        "Black Vise",  # deals X to the chosen player (SourceChosenPlayer)
        "Booby Trap",  # deals 10 to the triggering player (TriggeringPlayer)
    ],
)
def test_direct_damage_chosen_and_triggering_player(name):
    """Gap 4: a ``DealDamage`` whose target is a CHOSEN / TRIGGERING player node
    (``SourceChosenPlayer`` / ``TriggeringPlayer``) reaches a player — burn the
    ``_scope_from_player_node`` map didn't recognize. CR 120.1."""
    assert ("direct_damage", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        "Daring Thief",  # exchange control of a nonland permanent for an opp's
        "Djinn of Infinite Deceits",  # exchange control of two creatures
    ],
)
def test_gain_control_exchange_control(name):
    """Gap 5: an ``ExchangeControl`` swaps your permanent for an opponent's — you
    gain theirs (theft). phase's lossy IR maps exchangecontrol → the gain_control
    category, but the mirror keeps the exchange_control concept, so the theft lane
    now reads it (the routing the ``_control_exchange`` docstring anticipates).
    CR 701.12b / 110.2."""
    assert ("gain_control", "you", "") in _idents(name)


# ── batch hygiene ─────────────────────────────────────────────────────────────


def test_fixture_corpus_emits_only_manifest_served_keys():
    """Every key the lanes emit over the snapshot's phase records is manifest-served.

    NOT tautological (ADR-0014): the strangler-era in-extractor filter that
    once made this assertion unfalsifiable was deleted 2026-07-25 — the lanes
    now emit whatever they produce, so this is a live drift guard (the
    snapshot-corpus twin lives in test_signal_keys_real_cards.py)."""
    for card, rec in _corpus():
        root = strict_load_card(rec, _schema(), name=rec["name"])
        tree = as_signal_tree(build_concept_tree(root, name=rec["name"]))
        keys = {s.key for s in extract_crosswalk_signals(tree, keywords=_kw(card))}
        assert keys <= SERVED_SIGNAL_KEYS, rec["name"]


def test_every_snapshot_face_record_builds_its_face_tree():
    """Every phase face record the snapshot stores builds its own face tree once
    the record-level corrections run: ``face_tree`` never answers ``None``, and
    ``drifted_faces`` (what ``bump-phase-pin``'s tree-coverage step scans the
    corpus with) agrees.

    The invariant is per face record, not "a card has at least as many trees as
    records": ``build_trees`` adds a tree for a predefined token whose text phase
    left blank and one for a bulk face phase has no record for, so its count can
    pass while a face is missing. Phase's raw records always strict-load (the
    mirror is generated from them), so a face that drifts is a correction writing
    a node the mirror does not take. That is how Doran, Besieged by Time lost every
    signal at v0.131.0: the ``ClampMin`` unwrap exposed a ``Difference`` amount
    where its slot takes only some shapes, the strict load failed, and the card
    kept no tree, silently."""
    schema = _schema()
    lost = [
        rec["name"]
        for _card, rec in _corpus()
        if face_tree(rec, schema, oracle_id=rec.get("scryfall_oracle_id") or "") is None
    ]
    assert lost == []
    drifted = [n for _card, rec in _corpus() for n in drifted_faces([rec], schema)]
    assert drifted == lost


def test_drifted_faces_names_a_face_a_correction_breaks(monkeypatch):
    """The scan's failure path fires: a correction that writes an unknown node
    makes the face drift, and ``face_tree`` builds nothing for it."""
    from mtg_utils._card_ir import misparsed_shapes

    (rec,) = test_phase_records("Viscera Seer")
    schema = _schema()
    assert drifted_faces([rec], schema) == ()
    monkeypatch.setattr(
        misparsed_shapes, "correct_misparsed_shapes", lambda r: {**r, "bad": 1}
    )
    assert drifted_faces([rec], schema) == ("Viscera Seer",)
    assert face_tree(rec, schema, oracle_id=rec["scryfall_oracle_id"]) is None


# ── ADR-0035 Stage-3b (b) — overlay-correction stage + substrate-purity ───────


def test_overlay_stage_never_writes_into_the_l1_substrate():
    """The substrate-purity invariant over the WHOLE snapshot: the overlay stage
    decorates the Layer-2 concept overlay and leaves every Layer-1 phase-mirror
    node byte-identical AND the same object.

    This is the load-bearing safety property (ADR-0035): a correction that leaked
    into the frozen substrate — or swapped a mirror node for a rebuilt one — fails
    here loud, per card."""
    for _card, rec in _corpus():
        name = rec["name"]
        tree = build_concept_tree(
            strict_load_card(rec, _schema(), name=name), name=name
        )
        before_bytes = l1_bytes(tree)
        before_ids = [id(n) for n in _l1_nodes(tree)]
        corrected = apply_overlay_corrections(tree)
        # L1 byte-shape unchanged (never mutated in place) …
        assert l1_bytes(corrected) == before_bytes, name
        # … and every position holds the SAME object (never swapped). The stage
        # returns the input identity when it makes no correction.
        assert [id(n) for n in _l1_nodes(corrected)] == before_ids, name


def test_substrate_purity_guard_is_not_vacuous():
    """The guard's FAILURE path fires — proving the invariant is not silently
    vacuous.

    We simulate the exact illegal move an overlay arm could make: rebuild ONE L1
    mirror node and land the new object at its tree position (an arm writing L1
    would ``dataclasses.replace`` the frozen node, producing a distinct object).
    The rebuild is field-for-field IDENTICAL, so ``l1_bytes`` — the committed
    content check — cannot see the swap; the id-based ``_assert_substrate_pure``
    (the live guard) MUST. If this ever stops raising, the invariant has gone
    vacuous and every positive substrate-purity assertion is worthless."""
    tree = _raw_tree("Smite")
    before = _l1_identity(tree)

    unit = tree.units[0]
    effect0 = unit.effects[0]
    rebuilt_node = replace(effect0.node)  # byte-identical, NEW object
    assert rebuilt_node is not effect0.node
    assert rebuilt_node.to_dict() == effect0.node.to_dict()

    leaked_effect = replace(effect0, node=rebuilt_node)
    leaked_unit = replace(unit, effects=(leaked_effect, *unit.effects[1:]))
    leaked_tree = replace(tree, units=(leaked_unit, *tree.units[1:]))

    # The byte-check is BLIND to a byte-identical node-swap …
    assert l1_bytes(leaked_tree) == l1_bytes(tree)
    # … but the live id-based guard catches it. This is the load-bearing failure.
    with pytest.raises(SubstratePurityError):
        _assert_substrate_pure(before, leaked_tree)


def _corrected_effects(name: str):
    """The (before, after) concept-node pairs for one fixture card's effects."""
    tree = _raw_tree(name)
    corrected = apply_overlay_corrections(tree)
    pairs = []
    for ub, ua in zip(tree.units, corrected.units, strict=True):
        pairs.extend(zip(ub.effects, ua.effects, strict=True))
    return pairs


def test_overlay_dig_into_play_lands_category_on_overlay():
    """(b) _recover_dig_into_play: a reveal-until whose kept card enters the
    battlefield (Jalira) gets a COMPAT-only ``category='cheat_play'`` override —
    the signal-facing ``concept`` stays ``reveal_until`` (so the dig_until signal
    holds; the flip is compat-seam-only)."""
    hits = [
        a
        for _b, a in _corrected_effects("Jalira, Master Polymorphist")
        if a.category == "cheat_play"
    ]
    assert hits, "dig_into_play did not land"
    assert all(a.concept == "reveal_until" for a in hits)


def test_overlay_exile_removal_lands_category_and_subject():
    """(b) _recover_exile_removal: a single-target exile swallowed into a
    ``gain_life`` rider (Exile) gets ``category='exile'`` + a Creature subject on
    the overlay; the ``concept`` stays ``gain_life`` (lifegain signal holds)."""
    hits = [a for _b, a in _corrected_effects("Exile") if a.category == "exile"]
    assert hits
    assert hits[0].subject == ("Creature",)
    assert hits[0].concept == "gain_life"


def test_overlay_removal_target_subject_lands_subject():
    """(b) _recover_removal_target_subject: a destroy whose creature target phase
    dropped (Fatal Push; Smite was the pin until phase v0.104.0 typed its
    "target blocked creature") gains a Creature subject on the overlay."""
    hits = [
        a
        for b, a in _corrected_effects("Fatal Push")
        if a.concept == "destroy" and not b.subject and a.subject
    ]
    assert hits
    assert hits[0].subject == ("Creature",)


def test_overlay_edict_scope_lands_scope():
    """(b) _recover_edict_scope: a ``sacrifice`` whose sacrificer scope reads the
    controller (Dictate of Erebos) is re-scoped to ``opponents`` on the overlay."""
    hits = [
        a
        for b, a in _corrected_effects("Dictate of Erebos")
        if a.concept == "sacrifice" and b.scope != "opponents"
    ]
    assert hits
    assert hits[0].scope == "opponents"


def test_overlay_blink_returns_to_lands_marker():
    """(b) _recover_blink_returns_to: the exile half of a self-blink (Cloudshift)
    is stamped ``returns_to='battlefield'`` on the overlay."""
    hits = [
        a
        for b, a in _corrected_effects("Cloudshift")
        if a.returns_to and not b.returns_to
    ]
    assert hits
    assert hits[0].returns_to == "battlefield"


def test_overlay_graveyard_zones_lands_zone():
    """(b) _recover_graveyard_zones: a bounce whose graveyard origin phase
    dropped gains ``in:graveyard`` in the overlay ``zones``. Pin repointed
    at the v0.23.0 bump (task #84): the original pin (Aphetto Dredging) now
    carries native graveyard evidence (a ``ChangeZone`` with ``InZone:
    Graveyard`` target properties) so the arm correctly stands aside for it
    — Auntie's Snitch's self-recall trigger ("you may return ~ from your
    graveyard to your hand") is a still-served bounce-slice member (the
    arm's v0.23.0 re-census: 3 bounce-slice + ~57 make_token-slice cards)."""
    hits = [
        a
        for b, a in _corrected_effects("Auntie's Snitch")
        if "in:graveyard" in a.zones and "in:graveyard" not in b.zones
    ]
    assert hits


def test_overlay_graveyard_zones_native_stand_aside():
    """The graduation counterpart: Aphetto Dredging's recall now carries its
    graveyard origin STRUCTURALLY (phase v0.23.0 stamps ``InZone:
    Graveyard`` + ``Owned`` on the ChangeZone target), so the overlay
    recovery adds nothing — no corrected effect gains a zone the structural
    node didn't already have."""
    assert not [
        a
        for b, a in _corrected_effects("Aphetto Dredging")
        if "in:graveyard" in a.zones and "in:graveyard" not in b.zones
    ]


def test_overlay_stage_is_noop_when_no_arm_fires():
    """A card no arm touches is returned by identity (cheap, allocation-free)."""
    tree = _raw_tree("Grizzly Bears")
    assert apply_overlay_corrections(tree) is tree


# ── ADR-0038 W4 giant: graveyard_matters (structural arms + verified CR) ─────


def test_graveyard_matters_from_graveyard_target_filter():
    """Effect target/origin-in-graveyard arm: Gravedigger's ETB reads a
    ``ChangeZone`` whose target filter carries ``InZone: Graveyard`` +
    ``controller: You`` (CR 400.7 — the graveyard is a player's zone)."""
    assert ("graveyard_matters", "you", "") in _idents("Gravedigger")


def test_graveyard_matters_opponent_owned_graveyard():
    """The ``Owned`` property (not the top-level ``controller`` field, which
    describes the reanimation DESTINATION) names an opponent's graveyard —
    Ashen Powder's "creature card from an opponent's graveyard" (CR 400.7)."""
    assert ("graveyard_matters", "opponents", "") in _idents("Ashen Powder")


def test_graveyard_matters_delirium_condition():
    """Delirium (CR 400.7 zone + a card-types-among-graveyard-cards count):
    Grim Flayer's static P/T bonus is gated on a ``DistinctCardTypes``
    condition over a graveyard ``Zone`` source."""
    assert ("graveyard_matters", "you", "") in _idents("Grim Flayer")


def test_graveyard_matters_morbid_count_operand():
    """A death count is no graveyard payoff: Morbid ("if a creature died this
    turn") and Scavenging Ghoul's counter-per-death amount key off a
    battlefield-to-graveyard ``ZoneChangeCountThisTurn`` (CR 700.4: "dies"
    means "is put into a graveyard from the battlefield") — a death payoff
    (``death_matters``), not a payoff on cards in your graveyard."""
    keys = _keys("Scavenging Ghoul")
    assert "graveyard_matters" not in keys
    assert "death_matters" in keys


def test_graveyard_matters_last_resort_mirror_recovery():
    """The LAST-RESORT byte-mirror recovers a genuine "cares about your
    graveyard" reference the typed substrate carries no node for at all — an
    Unfinity sticker idiom (Clandestine Chameleon's "abilities of ... cards
    in your graveyard", Roxi's power keyed partly on "cards in your graveyard
    with an art sticker") parks as an ``Unimplemented`` static-parse residue
    with no allowlisted grammar token (CR 400.7 / 404). ADR-0038 W4 session
    adjudication: both are genuine members."""
    assert ("graveyard_matters", "you", "") in _idents("Clandestine Chameleon")
    assert ("graveyard_matters", "you", "") in _idents("Roxi, Publicist to the Stars")


def test_graveyard_matters_exclusion_clause_reversal():
    """ADR-0038 W5b RE-ADJUDICATION: the W4 giant's own per-clause exclusion
    of '"Name Sticker" Goblin's "enters from anywhere OTHER THAN a graveyard
    or exile" clause (``_GY_EXCLUSION_CLAUSE_RE``) was an UNVERIFIED
    judgment call. A fresh corpus measure shows legacy's real mirror
    invocation (``_signals_ir.py``'s call to ``_graveyard_matters_clauses``
    over the WHOLE ``kept_oracle``, no exclusion filter) DOES fire
    ``('graveyard_matters', 'you')`` for this card — confirmed directly
    against ``extract_signals_ir`` over the real card. CR 400.7: a card
    whose own ETB trigger is gated on NOT arriving from a graveyard still
    mechanically references the zone. The exclusion is removed."""
    assert ("graveyard_matters", "you", "") in _idents('"Name Sticker" Goblin')


# ── ADR-0038 W5b tails: graveyard_matters (structural arms + verified CR) ────


def test_graveyard_matters_trigger_arrival_from_anywhere():
    """Trigger zone-movement arm, ``origin is None`` case (CR 400.7 / 700.4):
    Kozilek, Butcher of Truth's "is put into a graveyard from ANYWHERE"
    trigger carries an explicitly unrestricted origin (``None``) — the
    OPPOSITE of a plain "dies" trigger's explicit ``origin='Battlefield'``.
    Only the explicit-battlefield shape is excluded; ``None`` is
    unrestricted and thus includes a battlefield-to-graveyard move too."""
    assert ("graveyard_matters", "you", "") in _idents("Kozilek, Butcher of Truth")


def test_graveyard_matters_trigger_arrival_enchanted_graveyard():
    """The same origin-is-None arrival read on a non-"from anywhere"-worded
    trigger: Tezzeret's Touch's "when enchanted artifact is put into a
    graveyard" carries no explicit origin qualifier either (CR 400.7)."""
    assert ("graveyard_matters", "you", "") in _idents("Tezzeret's Touch")


def test_graveyard_matters_craft_materials_graveyard_fuel():
    """Graveyard-fuel activation cost arm, Craft materials (CR 702.167a):
    Ore-Rich Stalactite's ``Craft with four or more red instant and/or
    sorcery cards`` cost is an ``ExileMaterials`` leaf whose ``materials``
    filter names graveyard cards as valid crafting fuel — the SAME
    ``InZone`` shape a target filter carries."""
    assert ("graveyard_matters", "you", "") in _idents(
        "Ore-Rich Stalactite // Cosmium Catalyst"
    )


def test_graveyard_matters_static_scaler_forces_you():
    """A static P/T-scaling count operand ALWAYS ALSO forces 'you' (CR
    400.7): Wight of Precinct Six's "+1/+1 for each creature card in your
    OPPONENTS' graveyards" fires BOTH the field's own 'opponents' scope
    AND a forced 'you' — a static's continuous value never reaches
    legacy's per-effect zone-tagging pass, so its raw fallback separately,
    unconditionally fires 'you' for a P/T scaler. Also proves the
    ``ZoneCardCount.scope`` PLURAL-form fix (``'Opponents'``, not
    ``'Opponent'`` — distinct from ``GraveyardSize.player``'s singular
    nested tag)."""
    idents = _idents("Wight of Precinct Six")
    assert ("graveyard_matters", "you", "") in idents
    assert ("graveyard_matters", "opponents", "") in idents


def test_graveyard_matters_static_scaler_offset_unwrap():
    """The static count-operand read unwraps an ``Offset`` scalar wrapper
    (CR 400.7): Nighthawk Scavenger's "power is equal to 1 PLUS the number
    of card types among cards in your opponents' graveyards" wraps its
    ``DistinctCardTypes`` ``Ref`` in an ``Offset(offset=1)`` for the
    "1 plus …" phrasing — :func:`_gy_unwrap_scalar` reaches through it."""
    idents = _idents("Nighthawk Scavenger")
    assert ("graveyard_matters", "you", "") in idents
    assert ("graveyard_matters", "opponents", "") in idents


def test_graveyard_matters_effect_multiply_unwrap():
    """The effect count-operand read unwraps a ``Multiply`` scalar wrapper:
    Silent-Chant Zubera's "gain 2 life FOR EACH Zubera that died this turn"
    wraps its ``ZoneChangeCountThisTurn`` ``Ref`` in a ``Multiply(factor=2,
    …)`` — reached, and read as the death count it is (CR 700.4), not a
    graveyard payoff."""
    keys = _keys("Silent-Chant Zubera")
    assert "graveyard_matters" not in keys
    assert "death_matters" in keys


def test_graveyard_matters_count_marker_condition_deep_scan():
    """``_graveyard_count_markers`` deep-scan fallback (CR 400.1): Avatar of
    Woe's ModifyCost condition ("if there are ten or more creature cards
    total in all graveyards, this spell costs {6} less") carries a genuine
    ``ZoneCardCount`` the condition-gate arm structurally excludes for
    ModifyCost statics — the deep-scan fallback (gated on no earlier arm
    having fired) reaches it via a different, ungated site."""
    assert ("graveyard_matters", "you", "") in _idents("Avatar of Woe")


def test_graveyard_matters_count_marker_oracle_phrase_fallback():
    """``_graveyard_count_markers`` deep-scan fallback, oracle-regex branch
    (CR 400.1): the Shrine cycle's "X is the number of cards in ALL
    GRAVEYARDS with the same name as that spell" strands the count in a
    free-text ``Variable`` qty with no typed count node at all —
    :data:`_GY_COUNT_PHRASE_RE` recovers it over the whole face oracle."""
    assert ("graveyard_matters", "you", "") in _idents("Aven Shrine")


def test_graveyard_matters_count_marker_gated_by_target_zone_count():
    """The oracle-regex fallback stays silent when a ``TargetZoneCardCount``
    (target-dependent, unresolvable owner — CR 400.7) is present anywhere,
    even though it can't itself resolve a scope: Eldritch Pact's "X is the
    number of cards in THEIR graveyard" is covered by the same real count
    node the mirrored old IR's own per-effect zone-tagging also reaches,
    so the fallback must not ALSO force an unwanted 'you'."""
    idents = _idents("Eldritch Pact")
    assert ("graveyard_matters", "you", "") not in idents
    assert ("graveyard_matters", "opponents", "") in idents


def test_graveyard_matters_count_marker_gated_by_scoped_player():
    """The oracle-regex fallback also stays silent for a ``ScopedPlayer``-
    owned ``ZoneCardCount`` (Into the Story's ModifyCost "if an opponent
    has seven or more cards in their graveyard" — CR 400.7): a REAL count
    node this narrow structural read can't resolve to a concrete scope on
    its own, but which the mirrored old IR's ``has_struct`` gate ALSO
    reaches — a single 'opponents' fire (the field's own scope), never
    ALSO a forced 'you' (unlike a genuine ``Ability.condition`` raw
    zone-tag elsewhere)."""
    idents = _idents("Into the Story")
    assert ("graveyard_matters", "opponents", "") in idents
    assert ("graveyard_matters", "you", "") not in idents


def test_graveyard_matters_modifycost_morbid_excluded():
    """Bone Picker's ModifyCost condition is the Morbid
    ``ZoneChangeCountThisTurn`` marker ("if a creature died this turn") —
    carries no literal "graveyard" word, and the old IR this lane mirrors
    never surfaces an ability object for it at all (CR 700.4 dies; not a
    graveyard-count reference the way Avatar of Woe's literal "in all
    graveyards" is)."""
    assert "graveyard_matters" not in _keys("Bone Picker")


def test_graveyard_matters_gated_evasion_split_reads_like_phantasm():
    """Expedition Lookout's "can attack as though it didn't have defender
    and it can't be blocked" is TWO statics since phase v0.94.0 — a
    ``CanAttackWithDefender`` and a sibling ``CantBeBlocked``, each gated
    on the same GraveyardSize(player=Opponent) condition. The
    ``CanAttackWithDefender`` half stays excluded from the CONDITION-GATE
    arm (the old IR's blind spot for that static-mode), but the
    ``CantBeBlocked`` half is an ordinary gated static — the Jace's
    Phantasm class: the field's own 'opponents' scope plus the arm's
    forced 'you'. (Through v0.86.0 phase folded both halves into the one
    ``CanAttackWithDefender`` static, so only the deep-scan fallback
    reached the count and fired 'opponents' alone.)"""
    idents = _idents("Expedition Lookout")
    assert ("graveyard_matters", "opponents", "") in idents
    assert ("graveyard_matters", "you", "") in idents


# ── ADR-0038 W6 endgame: graveyard_matters landfall (31 -> 0 live_only) ─────


def test_graveyard_matters_choose_from_zone_gain():
    """GAIN: Dawnbreak Reclaimer's "choose a creature card in an
    opponent's graveyard" is a ``ChooseFromZone`` node whose zone/owner
    live on its OWN top-level ``zone``/``zone_owner`` fields, not inside
    a ``.filter``/``.target`` sub-node ``effect_filter`` reads (its own
    ``.filter`` is a bare type-only filter with no ``InZone`` property at
    all) — an UNAMBIGUOUS ``Opponent`` owner tag, closed via the SAME
    ``_gy_player_scope`` mapper the count-operand arms already use. CR
    404.1."""
    idents = _idents("Dawnbreak Reclaimer")
    assert ("graveyard_matters", "opponents", "") in idents
    assert ("graveyard_matters", "you", "") in idents


def test_graveyard_matters_sibling_zone_tag_bleed_shed():
    """Necromancer's Covenant's "exile all creature cards from target
    player's graveyard, then create a 2/2 black Zombie creature token for
    each card exiled this way": the exile is graveyard HATE, read off the
    exile's own target — 'opponents', never 'you' — and the
    make_token sibling, which has nothing graveyard-related on its own node,
    adds nothing (the per-effect, filter-grounded reads never let a sibling
    inherit the exile's zone, the legacy whole-ability-raw over-fire)."""
    idents = _idents("Necromancer's Covenant")
    assert ("graveyard_matters", "opponents", "") in idents
    assert ("graveyard_matters", "you", "") not in idents
    assert ("token_maker", "you", "Zombie") in idents


def test_graveyard_matters_recipient_owner_conflation_shed():
    """SHED (LEGACY over-fire): Cavalier of Flame's dies trigger ("it
    deals X damage to each opponent ..., where X is the number of land
    cards in YOUR graveyard") explicitly references YOUR OWN graveyard
    as the count source, but the damage EFFECT's own recipient is
    opponent-directed — legacy's ``_gy_scope`` shortcuts on the
    effect's own recipient/actor scope (``e.scope in ('opp','each')``)
    BEFORE checking the raw text for an explicit "your graveyard" tell,
    so it fires 'opponents' even though CR 404.1 ties the referenced
    graveyard to a SPECIFIC player (you) independent of who the damage
    hits. The crosswalk's structural count-operand read correctly
    resolves 'you' from the filter's own (absent) ownership and never
    manufactures the conflated 'opponents'."""
    idents = _idents("Cavalier of Flame")
    assert ("graveyard_matters", "you", "") in idents
    assert ("graveyard_matters", "opponents", "") not in idents


def test_graveyard_matters_ambiguous_owner_catchall_shed():
    """SHED (LEGACY over-fire): Keeper of the Cadence's "{3}: Put target
    artifact, instant, or sorcery card from a graveyard on the bottom of
    its owner's library" names a graveyard with NO explicit owner AT
    ALL (a compound Or-of-three-types filter). Legacy's ``_gy_scope``
    has no "ambiguous" state — it unconditionally defaults to 'you' for
    ANY unresolved effect that reaches its ``in:graveyard`` zone gate,
    a guess the crosswalk's ``_gy_filter_scope`` deliberately declines
    for a compound filter with no explicit ``Owned``/``controller``
    (the SAME precedent already established for Pulse of Murasa /
    Exhume — a bare "from a graveyard" reference names NEITHER player,
    so it is genuinely ambiguous, not a self-default). The card still
    fires the byte-mirror's broad 'any' read (no
    ``('graveyard_matters','any')`` serve avenue exists, so this is
    inert either way) — never the manufactured 'you'. CR 404.1."""
    idents = _idents("Keeper of the Cadence")
    assert ("graveyard_matters", "any", "") in idents
    assert ("graveyard_matters", "you", "") not in idents


@pytest.mark.parametrize(
    "name", ["Luminous Phantom", "Generous Soul", "Chapel Shieldgeist"]
)
def test_graveyard_matters_mdfc_disturb_scope_quirk_shed(name):
    """SHED (documented functionally inert since 29d095dc): a
    Disturb-backed MDFC back face's self-replacement ("If ~ would be put
    into a graveyard from anywhere, exile it instead") is a genuine
    self-referential CR 404.1 zone interaction (the destination it
    replaces is the card's OWN owner's graveyard) — the crosswalk's
    PER-FACE read resolves it to 'you' (the SelfRef target defaults to
    the card's own controller). Legacy's WHOLE-CARD-JOINED mirror
    instead resolves 'any' for the same construct (a joined-face
    scope-computation artifact, not a genuine opponent/any-player
    reading — no ``('graveyard_matters','any')`` serve avenue exists,
    so the divergence carries zero functional consequence). 3
    representatives beyond the original commit's own precedent."""
    assert ("graveyard_matters", "you", "") in _idents(name)


# ── ADR-0038 W4 giant: artifacts_matter (structural arms + verified CR) ──────


def test_artifacts_matter_sac_cost_bare():
    """SAC-COST payoff, bare activated-ability cost: Atog's "Sacrifice an
    artifact: ~ gets +2/+2" is a ``T_cost__Sacrifice`` on the ability's OWN
    ``cost`` field (role=cost), not an effect — a COST is always paid by the
    activator (CR 601.2b / 602.2), so no opponent/edict gate applies here,
    unlike the effect-sac arm."""
    assert ("artifacts_matter", "you", "") in _idents("Atog")


def test_artifacts_matter_spell_additional_cost_sacrifice():
    """SAC-COST payoff, spell-level ``additional_cost``: Costly Plunder's "As
    an additional cost to cast this spell, sacrifice an artifact or
    creature" rides the card ROOT's ``additional_cost`` (CR 601.2b), a tree
    position no ability unit's own ``cost`` field reaches — merged onto the
    Spell-kind unit's ``costs`` by ``build_concept_tree`` so the existing
    per-unit cost walk sees it."""
    assert ("artifacts_matter", "you", "") in _idents("Costly Plunder")


def test_artifacts_matter_condition_type_gate():
    """CONDITION type-gate doer: Dhund Operative's "As long as you control an
    artifact, ~ gets +1/+0 and has deathtouch" is an ``IsPresent`` condition
    on the static ability (CR 603.2 — a continuously-checked static
    condition) whose filter names Artifact in its core types."""
    assert ("artifacts_matter", "you", "") in _idents("Dhund Operative")


def test_investigate_is_a_clue_maker_not_artifacts_matter():
    """Investigate (CR 701.16a: "Create a Clue token") MAKES an artifact
    (CR 205.3g) — Thraben Inspector is a Clue maker, not a card that cares
    about artifacts, so it fires clue_makers and never artifacts_matter."""
    idents = _idents("Thraben Inspector")
    assert ("clue_makers", "you", "") in idents
    assert ("artifacts_matter", "you", "") not in idents


def test_artifacts_matter_excludes_bargain_optional_alt_cost():
    """MANDATORY SHED (ADR-0038 W4 session adjudication): Ice Out's Bargain
    keyword ("you may sacrifice an artifact, enchantment, or token as you
    cast this spell") is an OPTIONAL additional cost whose target Or-filter
    ALSO carries the catch-all ``Permanent`` core type (a Token-typed
    Permanent filter, CR 702.166a) — a generic alt-cost, not an
    artifacts/enchantments build-around. The Permanent-in-list gate on the
    SAC-COST arm drops it."""
    assert "artifacts_matter" not in _keys("Ice Out")


def test_artifacts_matter_excludes_manland_self_animate():
    """Blinkmoth Nexus's "{1}: ~ becomes a 1/1 Blinkmoth artifact creature …
    It's still a land" animates itself (CR 613.1d): no type grant."""
    assert "artifacts_matter" not in _keys("Blinkmoth Nexus")


def test_artifacts_matter_excludes_symmetric_death_punisher():
    """MANDATORY SHED (ADR-0038 W4 session adjudication): Disciple of the
    Vault's "Whenever AN artifact is put into a graveyard from the
    battlefield, …" is a SYMMETRIC watcher (no ``controller: You`` on its
    ``valid_card``) that profits off ANY artifact dying, including an
    opponent's own removal (CR 700.4) — an artifact-death PUNISHER, not a
    "my deck wants artifacts" build-around. The TYPE-DIES doer requires an
    explicit YOUR-controlled watched subject; a symmetric one is excluded."""
    assert "artifacts_matter" not in _keys("Disciple of the Vault")


# ── ADR-0038 W5 tails: artifacts_matter deep descent + local type reads ──


@pytest.mark.parametrize("name", ["Zoyowa's Justice", "Rebuking Ceremony"])
def test_a_tuck_of_an_artifact_is_removal_not_an_artifacts_payoff(name):
    """A tuck of an artifact on the battlefield ("The owner of target artifact
    or creature … shuffles it into their library" — Zoyowa's Justice; "Put two
    target artifacts on top of their owners' libraries" — Rebuking Ceremony) is
    removal, as Shatter is: it says nothing of a deck that cares for artifacts
    (Dan, 2026-11-24)."""
    assert "removal" in _keys(name)
    assert "artifacts_matter" not in _keys(name)


def test_artifacts_matter_search_outside_game():
    """Golden Wish's "You may reveal an artifact or enchantment card you
    own from outside the game and put it into your hand." is the Wish
    idiom (CR 108.3) — the SAME type-restricted-search-target shape as
    tutor/dig, read locally by its own ``SearchOutsideGame`` typed tag
    (never routed through the shared ``tutor`` CONCEPT_MAP, which would
    also wrongly open the dedicated tutor SIGNAL lane for every Wish
    card — CR 701.23's "search your library" is a distinct action)."""
    idents = _idents("Golden Wish")
    assert ("artifacts_matter", "you", "") in idents
    assert ("enchantments_matter", "you", "") in idents
    assert "tutor" not in _keys("Golden Wish")


def test_reflexive_food_payment_is_a_food_payoff():
    """Nimble Hobbit's "Whenever ~ attacks, you may sacrifice a Food or pay
    {2}{W}. When you do, …" (CR 603.12 reflexive trigger) is an effect-role
    ``PayCost{cost: OneOf[Sacrifice(Food), Mana]}`` (phase v0.86.0+). The Food
    lane reads the payment's cost leaves, so it is a Food payoff — and, like
    every Treasure / Clue / Food / Blood sacrifice, not an artifacts_matter
    payoff (the ``artifact_sac_reflexive_payment_undecorated`` bridge retired
    2026-10-18)."""
    idents = _idents("Nimble Hobbit")
    assert ("food_matters", "you", "") in idents
    assert ("artifacts_matter", "you", "") not in idents


def test_opponent_paid_food_payment_is_not_your_food_payoff():
    """Machinery pin (synthetic IR — no real card parses this shape at phase
    v0.104.0): Nimble Hobbit's ``PayCost`` with its payer rewritten to
    ``TriggeringPlayer`` is a payment ANOTHER player makes, sacrificing their
    own Food, so it is no Food payoff of yours."""
    import copy

    rec = copy.deepcopy(apply_misreads(_record("Nimble Hobbit")))
    hits = 0

    def retarget(o: object) -> None:
        nonlocal hits
        if isinstance(o, dict):
            if o.get("type") == "PayCost":
                o["payer"] = {"type": "TriggeringPlayer"}
                hits += 1
            for v in o.values():
                retarget(v)
        elif isinstance(o, list):
            for v in o:
                retarget(v)

    retarget(rec)
    assert hits == 1
    rec["name"] = "Test Opponent-Paid Food Payment"
    root = strict_load_card(rec, _schema(), name=rec["name"])
    tree = as_signal_tree(build_concept_tree(root, name=rec["name"]))
    keys = {s.key for s in extract_crosswalk_signals(tree, keywords=frozenset())}
    assert "food_matters" not in keys


def test_artifacts_matter_become_copy_type_restricted_target():
    """Spirit of Resilience's "you may have this creature become a copy of
    an artifact or creature card from among those cards" is a TYPE-
    RESTRICTED copy-target (CR 707), the SAME shape as tutor/dig/
    SearchOutsideGame — an ORDINARY Clone's "becomes a copy of target
    creature" (a single bland Creature-only filter) stays silent by
    construction (the type-matters lane only fires on an Artifact/
    Enchantment CORE type, never bare Creature)."""
    assert ("artifacts_matter", "you", "") in _idents("Spirit of Resilience")
    assert "artifacts_matter" not in _keys("Clone")


def test_artifacts_matter_excludes_symmetric_edict_sheds():
    """MANDATORY SHEDS (ADR-0038 W5 tails adjudication, matching the
    enchantments_matter sibling's identical exclusion of the SAME two
    cards): "Each player sacrifices an artifact, a creature, an
    enchantment, a land, and a planeswalker of their choice." (Catch //
    Release's "Release" half) and "At the beginning of each player's
    upkeep, that player sacrifices an artifact, creature, or land of
    their choice." (Braids, Cabal Minion) are SYMMETRIC EDICTS (CR
    701.21a) — every player (or the upkeep's own ScopedPlayer, not just
    You) sacrifices their OWN choice, never a "my deck wants artifacts"
    fodder outlet; ``_sac_is_edict`` correctly rejects both."""
    assert "artifacts_matter" not in _keys("Catch // Release")
    assert "artifacts_matter" not in _keys("Braids, Cabal Minion")


def test_additional_cost_carrier_dargo():
    """ADR-0039 bridge phase — the ``build_concept_tree`` CARRIER fix. A
    root ``additional_cost`` (CR 601.2b) on a card with NO Spell-kind
    ability entry (Dargo, the Shipwrecker: its only parsed ability is the
    static cost-reduction rider) was silently dropped by the Spell-unit
    merge; the synthesized carrier unit now lands the computed cost
    concepts, so the artifact-fodder read fires. All-key corpus diff for
    the fix: 17 cards changed, ALL gains, zero losses."""
    assert "artifacts_matter" in _keys("Dargo, the Shipwrecker")


@pytest.mark.parametrize(
    ("name", "key"),
    [
        # Bargain-style optional additional-cost sacrifice — a genuine
        # discretionary outlet the carrier fix newly reaches (CR 601.2b;
        # 8 sacrifice_outlets gains corpus-wide).
        ("Agatha's Champion", "sacrifice_outlets"),
        # Additional-cost discard — a madness/delirium-enabling outlet
        # (6 discard_outlet gains corpus-wide).
        ("Lesser Masticore", "discard_outlet"),
    ],
)
def test_additional_cost_carrier_gain_classes(name, key):
    assert key in _keys(name)


@pytest.mark.parametrize(
    "name",
    [
        "Bello, Bard of the Brambles",
        "Ensoul Artifact",
        "March of the Machines",
        "Opalescence",
        # "becomes an artifact creature" — a type change, not a payoff
        "Titania's Song",
        "Karn's Touch",
        "Karn, Silver Golem",
    ],
)
def test_animation_static_is_not_an_artifacts_or_enchantments_payoff(name):
    """A static that makes noncreature artifacts / enchantments creatures is a
    layer-4 type change (CR 613.1d): ``animate_makers``, never the
    artifacts/enchantments payoff. Bello's "each non-Equipment artifact and
    non-Aura enchantment you control … is a 4/4 Elemental creature" used to fire
    both keys through the anthem arm (its set_pt / grant concepts) and the text
    mirror's "enchantment you control"."""
    idents = _idents(name)
    assert any(k == "animate_makers" for k, _s, _su in idents)
    assert not any(
        k in ("artifacts_matter", "enchantments_matter") for k, _s, _su in idents
    )


def test_adds_creature_type_reads_the_animation_static():
    """CR 613.1d: Bello's static adds the Creature type (an ``AddType``);
    Tempered Steel's anthem changes no type."""
    from mtg_utils._card_ir.crosswalk import adds_creature_type, iter_static_defs

    def animates(name: str) -> bool:
        return any(
            adds_creature_type(d)
            for u in _tree(name).units
            for d in iter_static_defs(u.node)
        )

    assert animates("Bello, Bard of the Brambles")
    assert not animates("Tempered Steel")


def test_named_filter_subtypes_skips_sacrificed_filters():
    """A filter naming Clue that the card counts or grants to is read (Five
    Hundred Year Diary's count, Merchant of Truth's "Clues you control have
    exalted"); a sacrificed filter is left to the sacrifice read (Nimble
    Hobbit's Food payment), and a token the card only makes names no filter."""
    from mtg_utils._card_ir.crosswalk import named_filter_subtypes

    def kinds(name: str) -> set[str]:
        return {k for u in _tree(name).units for k in named_filter_subtypes(u.node)}

    assert "clue" in kinds("Five Hundred Year Diary")
    assert "clue" in kinds("Merchant of Truth")
    assert "food" not in kinds("Nimble Hobbit")
    assert "clue" not in kinds("Thraben Inspector")


def test_starfield_of_nyx_animates_and_recurs_enchantments():
    """Starfield of Nyx animates (``animate_makers``) AND is a genuine
    enchantments payoff on its other lines: "return target enchantment card from
    your graveyard to the battlefield" and "as long as you control five or more
    enchantments"."""
    idents = _idents("Starfield of Nyx")
    assert ("animate_makers", "you", "Enchantment") in idents
    assert ("enchantments_matter", "you", "") in idents


@pytest.mark.parametrize(
    ("name", "ident"),
    [
        ("Chief of the Foundry", ("artifacts_matter", "you", "")),
        ("Tempered Steel", ("artifacts_matter", "you", "")),
        ("Sterling Grove", ("enchantments_matter", "you", "")),
    ],
)
def test_type_anthem_still_fires_the_payoff(name, ident):
    """A real artifact / enchantment anthem that makes nothing a creature keeps
    the anthem arm."""
    assert ident in _idents(name)


# ── ADR-0038 W4 giant: direct_damage (structural arms + verified CR) ─────────
#
# Census over the full commander-legal corpus (535 live_only, both=1157)
# decomposed into few structural classes, mechanism (a)/(b) per class:
#
#   * an ``Or`` target alternation ("target player or planeswalker" — CR
#     115.4's post-2020 template) the old scope arm never recursed into;
#   * a ``Typed`` target with EMPTY ``type_filters`` — phase's bare shape for
#     BOTH a controller-scoped player ("target opponent") and a fully
#     unrestricted recipient ("any other target"); only a POSITIVE type word
#     ever excludes;
#   * three bare zero-field player-designator marker tags the old scope arm
#     didn't recognize at all: ``ScopedPlayer`` ("that player" — a
#     per-player-loop back-reference), ``ParentTargetController`` ("that
#     permanent's/land's controller" — a controller is always a player, CR
#     102.1 / 109.5), ``DefendingPlayer`` ("defending player" — the attacked
#     player, CR 506.2);
#   * a damage effect buried inside a GRANTED activated/static ability's
#     ``.definition`` (a Sliver lord grant, an Aura-granted tap ability) the
#     flat per-unit ``effect_concepts`` walk never surfaces as its own
#     top-level concept — :func:`has_nested_damage_reaching_player`, the
#     ``has_nested_fight`` precedent (ADR-0038 W3 batch 3).
#
# MANDATORY SHED (ADR-0038 W4 session adjudication): the LEGACY regex mirror
# (``_signals_ir._DIRECT_DAMAGE_MIRROR``) carries a recipient-BLIND fallback
# clause (``\{t\}[^.]*?:[^.]*?deals? (?:\d+|x) damage``) meant to catch a
# tap-ability burn spell whose recipient parsing failed — but it fires on
# ANY ``{T}:``-costed damage ability regardless of recipient, over-firing on
# pure creature-removal tap abilities (Arashi, the Sky Asunder — "target
# creature with flying"; Ballista Squad — "target attacking or blocking
# creature", an ``Or`` of two Attacking/Blocking-typed alternatives, same
# bug) and the bare self-damage "deals N damage to you" drawback (Voltaic
# Visionary, Torture Chamber — a painland-style cost, CR 120.1's "an object
# that deals damage" excludes the controller unless explicitly targeted).
# Corpus audit: 88 live_only members are this exact class (66 ``Typed``, 22
# ``Or``-of-Attacking/Blocking) + 3 more are the self-damage variant — every
# one read structurally NOT-player-reaching; none is a genuine burn source.
# The key stays RESIDUAL this session (a diverse Unimplemented-residue tail
# remains — computed/complex damage amounts phase drops entirely, CR
# citations in the deferred report) but every structural class below is
# settled.


@pytest.mark.parametrize(
    "name",
    [
        "Lava Axe",  # "target player or planeswalker" — an Or(Player, Typed)
        "Aragorn, the Uniter",  # "target opponent" — Typed(tf=[], controller='Opponent')
        "Self-Destruct",  # "any other target" — Typed(tf=[], controller=None)
    ],
)
def test_direct_damage_or_and_empty_typed_reach(name):
    """(a) ``Or``-target recursion + empty-``type_filters`` ``Typed`` reach
    (CR 115.4 / 120.1): neither shape was readable by the pre-existing
    ``effect_reaches_player`` gate, which only recognized a NON-empty
    ``type_filters`` carrying the literal word "Player"."""
    assert ("direct_damage", "you", "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        "Ancient Runes",  # "that player" (per-player-loop) — ScopedPlayer
        "Ankh of Mishra",  # "that land's controller" — ParentTargetController
        "Falkenrath Perforator",  # "defending player" — DefendingPlayer
    ],
)
def test_direct_damage_bare_player_designator_marker_tags(name):
    """(a) three zero-field player-designator marker tags (CR 102.1 / 109.5
    controller-is-a-player; CR 506.2 defending player) the pre-existing scope
    arm didn't recognize at all."""
    assert ("direct_damage", "you", "") in _idents(name)


def test_direct_damage_nested_granted_ability():
    """(b) a damage effect buried inside an Aura-granted activated ability's
    ``GrantAbility.definition`` (Barbed Field's "Enchanted land has '{T}:
    ... deals 1 damage to any target.'") — :func:`has_nested_damage_
    reaching_player`, the ``has_nested_fight`` structural-fallback
    precedent."""
    assert ("direct_damage", "you", "") in _idents("Barbed Field")


def test_direct_damage_parent_target_sibling_aware():
    """A bare ``ParentTarget`` recipient is POSITION-relative (phase's
    back-reference tags bind to whatever earlier clause in the SAME ability
    produced the target) — ambiguous read alone, since a modal "instead"
    amendment quoting an earlier "target creature" carries the identical
    tag. Aggressive Sabotage's "Target player discards two cards. If this
    spell was kicked, it deals 3 damage to that player." resolves it by
    checking whether the SAME ability establishes an explicit player target
    elsewhere (:func:`_unit_has_target`) — it does (the Discard's own
    "target player"), so the ``ParentTarget`` damage recipient reaches."""
    assert ("direct_damage", "you", "") in _idents("Aggressive Sabotage")


# invariant: the base undid a false reading of this and held no test of it
def test_damage_to_an_abilitys_own_chosen_creature_is_no_players_loss():
    """Self-Destruct: "Target creature you control deals X damage to any other target
    and X damage to itself". The first X can hit a player; the second hits the creature
    the ability chose, which phase names by its place among the targets
    (``ParentTargetSlot``), so no opponent is said to lose life by it."""
    assert "direct_damage" in _keys("Self-Destruct")
    assert "lifeloss_makers" not in _keys("Self-Destruct")


@pytest.mark.parametrize(
    "name",
    [
        "Arashi, the Sky Asunder",  # {T}: ... target creature with flying — removal
        "Ballista Squad",  # {T}: ... target attacking or blocking creature — removal
        "Cruel Sadist",  # {2}{B},{T}: ... deals X damage to target creature — removal
    ],
)
def test_direct_damage_excludes_tap_ability_creature_only_shed(name):
    """MANDATORY SHED: the legacy ``{T}:``-costed damage regex fallback is
    recipient-BLIND and over-fires on pure creature removal (CR 120.1 — a
    creature/permanent-only recipient never reaches a player). The
    structural read correctly excludes both; the old regex mirror wrongly
    includes them (measured live_only, not reproduced).

    ADR-0039 W7: Cruel Sadist ('{2}{B}, {T}, Remove X +1/+1 counters from
    this creature: It deals X damage to target creature.') is a
    NEWLY-VERIFIED instance this session — its full printed oracle text has
    NO player-reaching clause at all (no "that creature's controller"
    rider, unlike Judgment Bolt's superficially-similar template), yet
    legacy's ``_DIRECT_DAMAGE_MIRROR`` fires anyway with an EMPTY raw quote
    via the same recipient-blind ``{T}:...deals damage`` alternative — a
    legacy ground-truth over-fire, not a genuine dropped clause, confirmed
    by direct comparison against the card's real text."""
    assert "direct_damage" not in _keys(name)


@pytest.mark.parametrize(
    "name",
    [
        "Voltaic Visionary",  # "{T}: ... deals 2 damage to you" — self, Controller
        "Torture Chamber",  # "deals damage to you" self + "target creature" removal
    ],
)
def test_direct_damage_excludes_bare_self_damage_shed(name):
    """MANDATORY SHED: a bare ``Controller`` recipient (the SOURCE's OWN
    controller — "deals N damage to you") is the incidental self-damage
    drawback, CR 120.1 — distinct from ``ParentTargetController``, which
    names a DIFFERENT (targeted/tracked) object's controller. The legacy
    regex mirror's recipient-blind ``{T}:``/bare-``to you`` fallback wrongly
    includes both (measured live_only, not reproduced)."""
    assert "direct_damage" not in _keys(name)


# ── ADR-0038 W5 tails: direct_damage (recovery.ALLOWLIST "damage" row) ───────
#
# Re-measured in a fresh worktree at the W4-giants HEAD: joined=31622, both
# 1157->1534, live_only 535->158 (unchanged from W4's own measurement — no
# drift). The diverse ~67-member Unimplemented-residue tail W4 banked as
# genuinely unrecoverable (computed damage amounts phase drops the WHOLE
# clause for) splits into two sub-classes on closer read: 85 corpus-wide
# residues tokenize to the shared clause grammar's pre-existing "damage" verb
# token (``deal[s] ... damage``) — 29 overlap direct_damage's own residual
# tail. Recovering those needs a recovery.ALLOWLIST row (not a NEW grammar
# verb — "damage" was already wired into ``_VERB`` for a different consumer)
# plus a LANE-level raw-text direction gate (a recovered node carries no
# typed ``target`` field): CR 120.1 "any target" / "each opponent" / "that
# player" / "defending player" / "target player" all reach; a bare "to you"
# stays the incidental self-damage exclusion (Iron Mastiff's own 1-9 d20 row
# never matches alone — its 10-19/20 sibling rows still fire the unit); a
# bare "target creature" (Whipkeeper) correctly stays excluded, joining the
# pre-existing creature-only shed class rather than closing a gap.
#
# Full-corpus ALL-KEYS before/after diff (recovery.ALLOWLIST with vs without
# the "damage" row): 32 changed cards, every gain scoped to ``direct_damage``
# except two adjudicated, benign side effects verified NOT to regress any
# pinned test (``include_membership``-gated, off by default in ``_idents``):
# (1) Crimson Honor Guard / Deathforge Shaman lose the STILL-residual
# ``voltron_matters`` key's OWN already-adjudicated "commander-damage
# MEMBERSHIP-fallback shed" fallback tell (see that key's own
# ``_STAGE4_RESIDUAL`` comment) — a genuine correction: once the card's
# damage effect is correctly read as its OWN burn plan, the generic
# commander-damage voltron guess correctly backs off; (2) Deathforge Shaman /
# Voracious Dragon gain ``wants_cloning`` LOW (a PROMOTED, production key) —
# their now-visible ETB damage effect correctly satisfies
# ``has_self_etb_value``'s "valuable ETB" test, a genuine improvement.
#
# Measured after the row: both 1534->1562, live_only 158->130 (28 closed —
# the 29-card overlap minus Whipkeeper, which correctly joins the shed class
# instead), crosswalk_only 119->123 (+4 genuine beyond-legacy gains: legacy's
# OWN oracle-text regex mirror, independent of this clause grammar, misses
# Enchanter's Bane / Searing Rays / Spiteful Repossession / Rumbling
# Aftershocks entirely). live_only STILL != exactly the shed class (Judgment
# Bolt / Liquid Fire / Synchronized Spellcraft / Cruel Sadist's second
# damage-to-controller clause is SILENTLY DROPPED by phase — no residue node
# at all, confirmed via direct tree dump, needs phase parser work; Vexing
# Arcanix's "target player" itself is lost upstream of the Unimplemented
# tail, RevealTop reads ``player=Controller()`` instead) — key stays
# RESIDUAL. CR 120.1 / 120.3 verified via rules-lookup this session.


def test_damage_recovery_row_closes_computed_amount_tail():
    """Soulblast's "deals damage to any target equal to the total power of
    the sacrificed creatures" (CR 120.1) — a total-power sacrifice tally
    phase's own amount grammar can't structure — lands as an Unimplemented
    residue the recovery.ALLOWLIST "damage" row re-decorates to
    "deal_damage"; the residue's "any target" phrase earns the seam's
    ``OTHER_PLAYER`` mark."""
    assert ("direct_damage", "you", "") in _idents("Soulblast")


@pytest.mark.parametrize(
    "name",
    [
        "Mjölnir, Storm Hammer",  # "each opponent equal to the number of..."
        "Crimson Honor Guard",  # "unless"-guarded "to that player"
        "Curse Artifact",  # "unless"-guarded "to that player"
        "Deathforge Shaman",  # kicker-scaled "target player or planeswalker"
    ],
)
def test_direct_damage_recovered_reach_words(name):
    """The recovered-node raw-read direction gate (no typed ``target`` field
    survives a computed-amount Unimplemented residue): "each opponent" /
    "that player" / "target player or planeswalker" all earn the seam's
    ``OTHER_PLAYER`` mark (CR 120.1). An "unless" guard on the damage
    (Crimson Honor Guard / Curse Artifact) doesn't change the recipient —
    still a genuine burn source, just a punisher/upkeep-tax shape."""
    assert ("direct_damage", "you", "") in _idents(name)


def test_direct_damage_recovered_modal_table_defending_and_opponent_reach():
    """Iron Mastiff's d20 modal table has THREE separate damage rows in ONE
    triggered ability: "1-9: ... to you" (self, correctly excluded — the
    incidental self-damage exclusion applies to a recovered node too),
    "10-19: ... to defending player", "20: ... to each opponent". The unit
    fires on the FIRST matching concept-node; the "defending player"/"each
    opponent" sibling rows reach even though the "to you" row alone would
    not (CR 506.4c defending player)."""
    assert ("direct_damage", "you", "") in _idents("Iron Mastiff")


def test_direct_damage_recovered_creature_only_stays_excluded():
    """Whipkeeper's "deals damage to target creature equal to the damage
    already dealt to it" (CR 120.1) recovers to "deal_damage" (the amount is
    a computed reference phase drops) but its recipient phrase is bare
    "target creature" — no player-reach word — so the seam marks no
    ``OTHER_PLAYER`` and the lane correctly excludes it. Joins the pre-existing creature-only tap-ability
    shed class rather than closing a genuine gap."""
    assert "direct_damage" not in _keys("Whipkeeper")


def test_direct_damage_recovery_false_senses_excluded():
    """Illusionary Mask's face-up-replacement clause LIST ("assigns or deals
    damage, is dealt damage, or becomes tapped" — CR 707.4a) and Skyway
    Robber's Escape rider (a granted trigger's quoted CONDITION mentioning
    "deals combat damage to a player", CR 510.1c — a categorically different
    mechanism than a spell/ability's own damage effect) are BOTH rejected at
    the recovery seam (``_NON_DAMAGE_SENSE``) — neither is a CR 120.1
    direct-damage EFFECT."""
    assert "direct_damage" not in _keys("Illusionary Mask")
    assert "direct_damage" not in _keys("Skyway Robber")


def test_direct_damage_beyond_legacy_gain_recovered_node():
    """Enchanter's Bane ("target enchantment deals damage equal to its mana
    value to its controller unless that player sacrifices it") and Rumbling
    Aftershocks ("deal damage to any target equal to the number of times
    that spell was kicked") are BEYOND-legacy gains: legacy's OWN oracle-
    text regex mirror (``_signals_ir._DIRECT_DAMAGE_MIRROR``, independent of
    this shared clause grammar) misses both entirely — the crosswalk's
    structural read is now MORE correct than legacy for this class, not
    merely reproducing it (CR 120.1)."""
    assert ("direct_damage", "you", "") in _idents("Enchanter's Bane")
    assert ("direct_damage", "you", "") in _idents("Rumbling Aftershocks")


# ── ADR-0038 W6 endgame: direct_damage (DamageAll.target reach + sheds) ──────


@pytest.mark.parametrize(
    "name",
    [
        "Aurelia, the Law Above",  # "deals 3 damage to each of your opponents"
        "Chandra, the Firebrand",  # a +1 loyalty deals damage to any target
    ],
)
def test_direct_damage_damage_all_target_reach(name):
    """(a) a ``DamageAll`` effect with NO ``player_filter`` can still reach a
    player through its ``target`` field, via the SAME
    :func:`~mtg_utils._card_ir.crosswalk._damage_target_reaches`
    discriminator ``DealDamage`` already uses (CR 120.1). Full-corpus scan:
    253 commander-legal ``DamageAll`` nodes carry no ``player_filter``; 238
    are Pyroclasm-shaped creature-typed sweeps (stay excluded — non-empty
    ``type_filters``, no "Player" word) and 15 are a multi-target burn spell
    or "each of your opponents" ability that serializes its recipient into
    ``target`` instead (this pair)."""
    assert ("direct_damage", "you", "") in _idents(name)


def test_direct_damage_excludes_creature_typed_damage_all_shed():
    """The SAME ``DamageAll.target`` reach carefully does NOT widen the
    Pyroclasm-shaped creature-only sweep: a non-empty ``type_filters``
    without the word "Player" stays removal, not burn (CR 120.1)."""
    assert "direct_damage" not in _keys("Pyroclasm")


@pytest.mark.parametrize(
    "name",
    [
        "Isengard Unleashed",  # damage DOUBLER (CR 614.1 replacement effect)
        "The Red Terror",  # damage-MATTERS trigger CONDITION, not its own effect
        "Charm Peddler",  # damage PREVENTION effect (CR 615.1) — deals none
    ],
)
def test_direct_damage_excludes_doubler_matters_prevention_shed(name):
    """MANDATORY SHED (ADR-0038 W6 endgame): a damage DOUBLER ("if a source
    you control would deal damage ... it deals double/triple that damage
    instead" — a CR 614.1 replacement effect), a damage-MATTERS trigger
    reading someone ELSE's damage as its trigger CONDITION rather than
    dealing its own (CR 603.2), and a damage-PREVENTION effect (CR 615.1 —
    deals no damage at all) are three categorically different, already-
    separate lanes from ``direct_damage`` per this module's own docstring
    ("Damage DOUBLERS are a separate lane"). None of the three has a
    ``DealDamage``/``DamageAll``/``DamageEachPlayer`` effect of ITS OWN
    reaching a player."""
    assert "direct_damage" not in _keys(name)


# ── ADR-0039 W7 endgame: direct_damage (PROMOTED — real gain + 14 bridges) ───


def test_direct_damage_sin_prodder_optional_for_player_marker():
    """REAL STRUCTURAL GAIN (not a bridge): Sin Prodder's "Any opponent may
    have you put that card into your graveyard. If a player does, ~ deals
    damage to that player..." names the CHOOSING player only via a bare
    ``optional_for='AnyOpponent'`` STRING marker on the ChangeZone sub-
    ability — no ``_SCOPE_FIELDS`` slot carries it.
    :func:`~mtg_utils._card_ir.crosswalk._unit_has_target`'s
    ``optional_for`` widening (corpus-verified: 26 commander-legal hits, 18
    ``AnyPlayer`` / 8 ``AnyOpponent``, Sin Prodder the ONLY one whose
    ``direct_damage`` membership turns on it) resolves the sibling bare
    ``ParentTarget`` damage recipient back to that player. CR 102.1 (a
    controller/chooser is always a player)."""
    assert ("direct_damage", "you", "") in _idents("Sin Prodder")


@pytest.mark.parametrize(
    "name",
    ["Judgment Bolt", "Liquid Fire", "Synchronized Spellcraft"],
)
def test_direct_damage_bridge_creature_and_controller_dropped(name):
    """BRIDGE ``dmg_creature_and_controller_dropped``: "deals N damage to
    target creature and X damage to that creature's controller" (CR 102.1
    — a controller is a player) — phase structures only the creature half;
    the controller-damage half carries no node anywhere. 3 hits corpus-wide
    (of 48 cards sharing the wording, 45 are ALREADY served via a real
    typed target — no bridge needed for those)."""
    assert ("direct_damage", "you", "") in _idents(name)


def test_direct_damage_bridge_vexing_arcanix_reveal_misread_damage_drop():
    """BRIDGE ``vexing_arcanix_reveal_misread_damage_drop``: "... they put
    it into their graveyard and ~ deals 2 damage to them" — the trailing
    damage clause is dropped after an ``Unimplemented(name='otherwise')``
    residue (CR 120.1)."""
    assert ("direct_damage", "you", "") in _idents("Vexing Arcanix")


def test_direct_damage_bridge_curse_shaken_faith_enchant_player_them():
    """BRIDGE ``curse_shaken_faith_enchant_player_them``: "Enchant player" +
    "... this Aura deals 2 damage to them" (CR 303.4c) — the Aura's OWN
    enchant-target TYPE lives nowhere in the tree (``AttachedTo`` is a bare
    zero-field marker), so the sibling ``ParentTarget`` damage recipient
    can never structurally resolve. Curse of the Pierced Heart's
    structurally-identical-looking clause stays UNaffected — it's already a
    typed ``Or[TriggeringPlayer, Typed(Planeswalker)]`` target, no bridge
    needed."""
    assert ("direct_damage", "you", "") in _idents("Curse of Shaken Faith")
    assert ("direct_damage", "you", "") in _idents("Curse of the Pierced Heart")


def test_direct_damage_bridge_flames_blood_hand_headline_clause_drop():
    """BRIDGE ``flames_blood_hand_headline_clause_drop``: the HEADLINE
    sentence "~ deals 4 damage to target player or planeswalker." is
    dropped wholesale — only the third sentence's replacement effect
    survives as a unit (CR 120.1)."""
    assert ("direct_damage", "you", "") in _idents("Flames of the Blood Hand")


def test_direct_damage_valakut_exploration_graduated_structural():
    """Valakut Exploration GRADUATED off the ``valakut_exploration_trailing_
    clause_drop`` ledgered bridge at the v0.66.0 pin bump: phase-rs/phase
    #7047 (v0.48.0) parses the existential exiled-with intervening-if, so the
    trailing "then ~ deals that much damage to each opponent" clause lands
    as a SequentialSibling-chained ``DamageEachPlayer{player_filter:
    Opponent}`` the lane reads structurally (CR 120.1). Membership preserved,
    mechanism graduated — the bridge row is deleted."""
    from mtg_utils._card_ir.crosswalk import has_nested_damage_reaching_player

    assert any(
        has_nested_damage_reaching_player(u.node)
        for u in _tree("Valakut Exploration").units
    )
    assert ("direct_damage", "you", "") in _idents("Valakut Exploration")


def test_direct_damage_avatar_aang_fifth_conjunct():
    """A FIVE-effect ``SequentialSibling`` conjunction (gain life, draw, put
    counters, deal damage): through v0.94.0 phase's chain stopped after the
    fourth effect and the ``avatar_aang_conjunction_tail_drop`` ledger bridge
    served "he deals 4 damage to each opponent"; v0.104.0 carries the fifth
    conjunct, so the read is structural. Pinned via the transformed back
    face's own name ("Aang, Master of Elements") — the front face ("Avatar
    Aang") carries neither this trigger nor the damage clause."""
    assert ("direct_damage", "you", "") in _idents("Aang, Master of Elements")


def test_direct_damage_bridge_insult_injury_aftermath_face_unparsed():
    """BRIDGE ``insult_injury_aftermath_face_unparsed``: Insult // Injury's
    Aftermath back face ("Injury deals 2 damage to target creature and 2
    damage to target player or planeswalker") gets ZERO units in its
    ``ConceptTree`` — neither phase's own parse nor the W2c text-only
    fallback structures this face at all (the ``lure_makers`` "Lead"
    precedent's zero-typed-substrate shape, CR 120.1)."""
    tree = _text_only_face_tree("Insult // Injury", "Injury")
    assert tree is not None
    assert tree.units == ()  # zero typed substrate — text idioms only
    idents = {
        (s.key, s.scope, s.subject)
        for s in extract_crosswalk_signals(as_signal_tree(tree), keywords=frozenset())
    }
    assert ("direct_damage", "you", "") in idents


def test_direct_damage_karn_living_legacy_emblem_tap_cost_damage():
    """The [-7] emblem's granted "Tap an untapped artifact you control: This
    emblem deals 1 damage to any target." is parked entirely as an opaque
    emblem_creation residue; the recovery stage reads the grant's own damage
    instruction after its cost (a ledger row through phase v0.104.0's bump).
    Koth of the Hammer's structurally-identical-looking emblem stays
    UNaffected — its Mountain-static grant is already served via a
    different, already-structural path."""
    assert ("direct_damage", "you", "") in _idents("Karn, Living Legacy")


def test_direct_damage_bridge_captain_rex_nebula_crash_land_final_step_drop():
    """BRIDGE ``captain_rex_nebula_crash_land_final_step_drop``: the
    granted "Crash Land" trigger decomposes into a REAL typed chain
    (``Unimplemented('crash')`` -> ``RollDie`` -> ``Sacrifice``) whose own
    ``sub_ability`` terminates at ``Sacrifice`` — the final "it deals that
    much damage to any target" step carries no node (CR 120.1)."""
    assert ("direct_damage", "you", "") in _idents("Captain Rex Nebula")


@pytest.mark.parametrize(
    "name",
    ["Maestros Diabolist", "Pugnacious Pugilist"],
)
def test_direct_damage_devil_token_quoted_grant_structural(name):
    """ADR-0039 task #82 grammar sprint (graduated off the ledger): "create
    a tapped and attacking 1/1 red Devil creature token with 'When this
    token dies, it deals 1 damage to any target.'" is ONE ``Unimplemented
    (name='create', ...)`` residue whose dominant verb token is "create,"
    through phase v0.94.0, served by a synthesis arm. Phase v0.104.0 types the
    quoted grant, so the arm retired and the structural read serves it (CR
    120.1)."""
    assert ("direct_damage", "you", "") in _idents(name)


def test_direct_damage_bridge_ellie_vengeful_hunter_damage_half_dropped():
    """BRIDGE ``ellie_vengeful_hunter_damage_half_dropped``: "Pay 2 life,
    Sacrifice another creature: ~ deals 2 damage to target player and gains
    indestructible until end of turn." collapses into a single
    ``GenericEffect`` carrying ONLY the keyword-grant half
    (``AddKeyword(Indestructible)``) as a typed static-ability
    modification; the damage half is dropped entirely (CR 120.1)."""
    assert ("direct_damage", "you", "") in _idents("Ellie, Vengeful Hunter")


def test_direct_damage_keranos_effect_structure_structural():
    """ADR-0039 task #82 grammar sprint (graduated off the ledger):
    Keranos, God of Storms's three-sentence reveal-and-punish ability
    fails phase's OWN effect-sentence parser wholesale — an
    ``Unimplemented(name='effect_structure', ...)`` diagnostic residue (a
    genuine upstream parse failure; Grolnok / Mairsil share the same
    diagnostic name for unrelated idioms and stay open bridge rows).
    Since phase v0.104.0 the recovery stage reads the residue instruction by
    instruction, so "Keranos deals 3 damage to any target" is a recovered
    damage clause ``_direct_damage`` reads (its synthesis arm retired)."""
    assert ("direct_damage", "you", "") in _idents("Keranos, God of Storms")


def test_direct_damage_bridge_kaboom_trailing_clause_drop():
    """BRIDGE ``kaboom_trailing_clause_drop``: the top-level
    ``TargetOnly(target=Player())`` DOES structurally choose "target
    players or planeswalkers," but the trailing "~ deals damage equal to
    that card's mana value to that player or planeswalker" clause after the
    ``RevealUntil`` sub-ability chain is dropped entirely — no node ties
    the computed amount back to the established target (CR 120.1)."""
    assert ("direct_damage", "you", "") in _idents("Kaboom!")


@pytest.mark.parametrize(
    "name",
    ["Goblin Barrage", "Unstable Footing"],
)
def test_direct_damage_bridge_kicker_ptplayer_modal_new_target(name):
    """BRIDGE ``kicker_ptplayer_modal_new_target``: a kicker-mode's own NEW
    "target player or planeswalker" choice (CR 702.33d — "if a player
    chooses to pay a kicker cost... that spell has been kicked"; not a
    back-reference) is tagged ``ParentTarget``, the SAME bare marker a
    genuine back-reference (Aggressive Sabotage) uses — with no sibling
    player-reaching field in the SAME unit, ``_unit_has_target``
    correctly can't resolve it (this module's own documented Fiery-
    Impulse-collision caution)."""
    assert ("direct_damage", "you", "") in _idents(name)


# ── ADR-0038 W4 giant: enchantments_matter (structural arms + verified CR) ───


@pytest.mark.parametrize(
    "name",
    [
        "Ironclad Slayer",  # "return target Aura or Equipment card ... to your hand"
        "Retether",  # "Return each Aura card from your graveyard to the battlefield"
        "Iridescent Drake",  # "put target Aura card from a graveyard onto the bfield"
    ],
)
def test_enchantments_matter_aura_subtype_recursion(name):
    """AURA-SUBTYPE RECURSION fallback (:func:`_type_recursion_lanes`): a
    graveyard-recursion target filtered to the SUBTYPE ``Aura`` (not the
    core type ``Enchantment``) carries ``card_types=()`` in phase's typed
    filter — ``_typed_matters_lanes`` alone returns nothing, so the
    recursion arms (``change_zone`` / ``put_library_position`` /
    ``cast_from_zone``) need the Aura-subtype fallback. CR 303.4: Aura is
    an Enchantment subtype, so a subtype-only recursion target still opens
    a LOOSE ``enchantments_matter`` member."""
    assert ("enchantments_matter", "you", "") in _idents(name)


def test_enchantments_matter_and_condition_descent():
    """AND-CONDITION LEAF descent (:func:`_condition_leaves`): "if you
    control an artifact and an enchantment" (When We Were Young, Okiba
    Salvage, Banishing Slash) types as ONE ``T_condition__And`` wrapping
    TWO ``QuantityCheck`` leaves (one per type) — the flat ``tag_of``
    switch on the condition-gate arm can't read a compound tag directly,
    so it needs to descend to the leaves first. CR 603.4 (the "intervening
    if" / conditional-ability check applies per stated condition)."""
    assert ("enchantments_matter", "you", "") in _idents("When We Were Young")
    assert ("enchantments_matter", "you", "") in _idents("Okiba Salvage")
    assert ("enchantments_matter", "you", "") in _idents("Banishing Slash")


def test_enchantments_matter_graveyard_recursion_filter():
    """ "Return ... target enchantment card ... from your graveyard to your
    hand" (Reconstruct History) is a MODAL multi-type recursion phase structures
    as several SEPARATE single-target effects; each target filter names an
    enchantment card you own (CR 115.1/400.7 — a modal "up to one target X
    card" clause per type)."""
    assert ("enchantments_matter", "you", "") in _idents("Reconstruct History")


def test_enchantments_matter_constellation_delayed_trigger():
    """ "Whenever a creature or enchantment you control enters this turn, draw
    a card" (Rite of Harmony) is a constellation-style delayed ETB trigger on an
    INSTANT (CR 603.7a), read off the delayed watcher (CR 603.2)."""
    assert ("enchantments_matter", "you", "") in _idents("Rite of Harmony")


def test_enchantments_matter_affinity_keyword_line():
    """AFFINITY-FOR-ENCHANTMENTS doer (the enchantment sibling of the
    existing AFFINITY-FOR-EQUIPMENT arm): "Affinity for enchantments"
    (Brine Giant) is a bare KEYWORD LINE — the reminder text carrying "for
    each enchantment you control" is stripped by ``_kept`` (parenthetical),
    so the ``you control`` regex branch never sees it, and phase's raw
    keyword node isn't in the typed substrate's unit walk. CR 702.41a
    ("Affinity for [text]" means "costs {1} less ... for each [text] you
    control")."""
    assert ("enchantments_matter", "you", "") in _idents("Brine Giant")


@pytest.mark.parametrize(
    "name",
    [
        "Gaius van Baelsar",  # "Each player sacrifices ... an enchantment of choice"
        "Pick Your Poison",  # "Each opponent sacrifices ... an enchantment of choice"
        "Simplify",  # "Each player sacrifices an enchantment of their choice"
    ],
)
def test_enchantments_matter_excludes_enchantment_edict_shed(name):
    """MANDATORY SHED (ADR-0038 W4 session adjudication): "Each
    player/opponent sacrifices an enchantment of their choice" is an EDICT
    — the SACRIFICER is a DIFFERENT player than the one who ends up with
    fewer enchantments, so this is removal/disruption, not a "my deck
    wants enchantments" build-around (CR 701.21a — a player can only
    sacrifice a permanent THEY control; an edict's mislabeled
    ``controller: You`` target filter is the SAME shape
    ``_sac_is_edict`` already rejects for the artifacts sibling —
    Baleful Beholder's "Each opponent sacrifices an enchantment")."""
    assert "enchantments_matter" not in _keys(name)


def test_enchantments_matter_excludes_symmetric_library_reset_shed():
    """MANDATORY SHED (ADR-0038 W4 session adjudication): Harmonic
    Convergence's "Put all enchantments on top of their owners' libraries"
    is a SYMMETRIC reset (the target filter's ``controller`` is unset —
    it moves YOUR enchantments AND every opponent's) — a hate/answer
    effect for an enchantment-heavy table, not a "my deck wants
    enchantments" build-around (CR 205.2 defines Enchantment as the
    affected card type; the symmetric-controller exclusion mirrors the
    artifacts sibling's TYPE-DIES doer, which excludes a symmetric
    "any artifact dies" punisher the same way)."""
    assert "enchantments_matter" not in _keys("Harmonic Convergence")


@pytest.mark.parametrize(
    "name", ["Smoke Spirits' Aid", "Ellivere of the Wild Court", "Monstrous Rage"]
)
def test_enchantment_token_maker_is_not_an_enchantments_payoff(name):
    """CR 205.3h: Role / Aura tokens are enchantments (CR 111.10j-r: the Role
    tokens are Aura Role enchantment tokens), so these cards MAKE enchantments —
    the doer side, counted as the Enchantments avenue's depth by its serve, never
    the enchantments_matter payoff (Smoke Spirits' Aid's recovered Aura token;
    Ellivere's and Monstrous Rage's Roles): the maker carries the subject
    ``token`` (Phase B, 2026-10-20), which the serve reads as depth."""
    idents = _idents(name)
    assert ("enchantments_matter", "you", "") not in idents
    assert ("enchantments_matter", "you", "token") in idents


def test_enchantment_creature_token_maker_keeps_only_its_cast_payoff():
    """Daxos the Returned makes enchantment creature tokens (a maker) and gets an
    experience counter whenever you cast an enchantment spell (a cast payoff)."""
    idents = _idents("Daxos the Returned")
    assert ("enchantments_matter", "you", "cast") in idents
    assert ("enchantments_matter", "you", "") not in idents


@pytest.mark.parametrize(
    ("name", "ident"),
    [
        ("Eidolon of Blossoms", ("enchantments_matter", "you", "")),  # constellation
        ("Setessan Champion", ("enchantments_matter", "you", "")),
        ("Puresteel Paladin", ("artifacts_matter", "you", "")),
        ("Sythis, Harvest's Hand", ("enchantments_matter", "you", "cast")),
        ("Enchantress's Presence", ("enchantments_matter", "you", "cast")),
        # "Whenever you cast an Aura, Equipment, or Vehicle spell": the subtypes'
        # card types (CR 205.3g/h).
        ("Sram, Senior Edificer", ("artifacts_matter", "you", "cast")),
        ("Sram, Senior Edificer", ("enchantments_matter", "you", "cast")),
    ],
)
def test_type_payoff_subject_separates_cast_from_enters(name, ident):
    """An enters trigger (CR 603.6a) fires on a permanent put onto the
    battlefield; a cast trigger (CR 601.2i) only on a cast spell — subject
    ``cast`` keeps the two apart on the same key."""
    assert ident in _idents(name)
    key, scope, subject = ident
    other = (key, scope, "" if subject == "cast" else "cast")
    assert other not in _idents(name)


# ── ADR-0039 W8 (KEPT-twelve wave) — copy_limit / base_power_matters /
# damage_redirect PROMOTED off the legacy IR arm ─────────────────────────────


def test_copy_limit_fires_unlimited():
    """CR 100.2a: Relentless Rats' "A deck can have any number of cards
    named Relentless Rats" is phase's ``deck_copy_limit: Unlimited`` —
    read off the new :attr:`ConceptTree.many_copies` typed field."""
    assert ("copy_limit", "you", "") in _idents("Relentless Rats")


def test_copy_limit_fires_upto_at_least_two():
    """Shadowborn Apostle's "up to seven cards named Shadowborn Apostle" is
    ``deck_copy_limit: UpTo(7)`` — >= 2, so ``many_copies`` is True (the
    ``UpTo:1`` RESTRICTS-to-one-copy shape, Vazal's Megalegendary, is
    excluded by construction, verified in ``card_ir._allows_many_copies``'s
    OWN docstring)."""
    assert ("copy_limit", "you", "") in _idents("Shadowborn Apostle")


def test_base_power_matters_structural_reference():
    """CR 613.4b sentence 2 (verified via rules-lookup this session): Rapid
    Augmenter's "another creature you control with base power 1" is a typed
    ``PtComparison(scope='Base')`` node in phase v0.20.0 — the graduation
    off the old IR's regex-recovered ``BasePtRef`` marker."""
    assert ("base_power_matters", "you", "") in _idents("Rapid Augmenter")


def test_base_power_matters_excludes_current_power_scope():
    """Colossal Majesty's "a creature with power 4 or greater" is
    ``scope='Current'`` — the lane must NOT fire on it (that's
    power_matters territory, CR 208.1)."""
    assert "base_power_matters" not in _keys("Colossal Majesty")


def test_base_power_matters_conjunctive_bridge_duskana():
    """The former ``duskana_bess_base_pt_and_toughness_ref`` ledgered
    bridge, then a synthesis arm: phase dropped the CONJUNCTIVE "base power and
    toughness 2/2" reference (Duskana's ETB draw-per) through v0.94.0. Phase
    v0.104.0 types it as a ``PtComparison``, so the structural read serves it."""
    assert ("base_power_matters", "you", "") in _idents("Duskana, the Rage Mother")


def test_base_power_matters_conjunctive_bridge_bess():
    """The same conjunctive-drop idiom, Bess's counter-per-ETB trigger
    ("one or more other creatures you control with base power and
    toughness 1/1")."""
    assert ("base_power_matters", "you", "") in _idents("Bess, Soul Nourisher")


def test_base_power_matters_structural_gain_angelic_aberration():
    """Beyond-legacy structural gain (ADR-0039 W8, adjudicated genuine): the
    typed scope='Base' read also catches "sacrifice any number of creatures
    each with base power or toughness 1 or less" — a real CR 613.4b
    base-P/T-reference SELECTION (for a sacrifice cost), the SAME idiom
    class as the live members, just a cost-side selection instead of a
    reward-side one. The old IR's whole-oracle "creature(s) you control/own
    with base power/toughness" anchor MISSES it (no "you control/own"
    between "creatures" and "with" here — "creatures each with...")."""
    assert ("base_power_matters", "you", "") in _idents("Angelic Aberration")


def test_damage_redirect_arm_a_self_prevention():
    """The b12 byte-identical mirror, ARM A (``_detect_self_damage_
    prevention``): Cho-Manno's "Prevent all damage that would be dealt to
    Cho-Manno" — the name-aware self-shield idiom (CR 615), a settled KEPT
    (spec §G — the typed ``redirect_target`` field exists on only 8 corpus
    replacements and this card carries none)."""
    assert ("damage_redirect", "you", "") in _idents("Cho-Manno, Revolutionary")


def test_damage_redirect_arm_b_redirect_clause():
    """The b12 byte-identical mirror, ARM B (``_DAMAGE_REDIRECT_MIRROR``):
    Nomads en-Kor's "The next 1 damage that would be dealt to this creature
    this turn is dealt to target creature you control instead" — the
    genuine CR 614.9 redirection-effect idiom."""
    assert ("damage_redirect", "you", "") in _idents("Nomads en-Kor")


@pytest.mark.parametrize("name", ["Gideon's Sacrifice", "Harm's Way"])
def test_damage_redirect_arm_c_typed_redirection_shield(name):
    """ARM C (``reads.redirects_damage_from_you``): a typed
    ``CreateDamageReplacement`` moving damage dealt to you and permanents you
    control onto another object — Gideon's Sacrifice's "is dealt to the chosen
    permanent instead", Harm's Way's "is dealt to any target instead" (CR
    614.9, a redirection effect). Neither says "that damage", so the clause
    mirror misses both; Gideon's Sacrifice fired nothing but a superfriends
    false positive before (Blame Game precon audit)."""
    assert ("damage_redirect", "you", "") in _idents(name)


@pytest.mark.parametrize("name", ["Pariah", "Palisade Giant"])
def test_damage_redirect_arm_c_static_redirection(name):
    """ARM C's static form: a ``DamageDone`` replacement with a
    ``redirect_target`` — "All damage that would be dealt to you is dealt to
    enchanted creature instead" (Pariah), "… to you and other permanents you
    control is dealt to ~ instead" (Palisade Giant). A CR 614.9 redirection
    effect that read only as ``damage_prevention`` before."""
    assert ("damage_redirect", "you", "") in _idents(name)


@pytest.mark.parametrize("name", ["Samite Blessing", "Security Blockade"])
def test_damage_prevention_reads_a_granted_prevention(name):
    """A GRANTED "{T}: Prevent the next 1 damage that would be dealt to …"
    (an Aura's grant to the enchanted creature or land) is a CR 615
    prevention source, read through ``iter_nested_granted_effect_concepts``."""
    assert ("damage_prevention", "you", "") in _idents(name)


@pytest.mark.parametrize(
    ("name", "fires"),
    [
        ("Rite of Passage", True),  # a creature you control is dealt damage
        ("Druid's Call", True),  # the enchanted creature is dealt damage
        ("Spiteful Shadows", True),
        ("Boros Reckoner", False),  # "whenever ~ is dealt damage": itself only
        ("Brash Taunter", False),
    ],
)
def test_damage_received_matters_watches_another_creature(name, fires):
    """A ``DamageReceived`` trigger watching a creature you control or the
    enchanted creature pays off damage soaked by a redirect (CR 614.9); a
    self watcher never sees a hit redirected away from it."""
    assert (("damage_received_matters", "you", "") in _idents(name)) is fires


def test_damage_redirect_skips_a_life_floor():
    """Worship moves no damage anywhere (its ruling: the damage is still
    dealt, it just can't lower your life below 1), so it is no redirect."""
    assert "damage_redirect" not in _keys("Worship")


# ── task #84: phase v0.23.0 bump — corpus-diff GAIN-class pins ────────────────
# One positive pin per gained key class of the bump's adjudicated corpus diff
# (three for the two classes over 5 cards), each a genuine upstream recall
# improvement: v0.21-v0.23 parsed a previously-Unimplemented / mis-shaped
# clause into real typed structure the existing lane arms now read. The
# LOSS-side adjudications live next to their lanes (Generator Servant's
# mana-ability shed in test_activated_ability_cost_census, the voltron
# has_other_plan ride-alongs in test_signals_floor.py).


@pytest.mark.parametrize(
    ("name", "key"),
    [
        # creature_recursion (+228 — the recall lane restored; the Bounce →
        # ChangeZone(origin: Graveyard) migration port, CR 700.4/404):
        ("Aphetto Dredging", "creature_recursion"),  # tribal GY→hand recall
        ("Archenemy's Charm", "creature_recursion"),  # modal-arm recall
        ("Avengers Quinjet", "creature_recursion"),  # trigger-modal recall
        # creatures_matter (+9 — conditional/predicate statics now parse,
        # CR 604.3): untapped-team anthem, face-down team care, mana-ability
        # team pump.
        ("Secret Plans", "creatures_matter"),
        ("Etrata, Deadly Fugitive", "creatures_matter"),
        ("Raggadragga, Goreguts Boss", "creatures_matter"),
        # conjure_makers (+7 — the Conjure ACTION now typed; digital-only
        # mechanic, no CR number — DD-series digital supplement):
        ("Mine Security", "conjure_makers"),
        ("Jessie Zane, Fangbringer", "conjure_makers"),
        ("Sandcloud Harbinger", "conjure_makers"),
        # mass_removal: the Radiance shared-color sweep now parses as a
        # DamageAll (CR 115.10; Cleansing Beam). The same-name sweep (Bile
        # Blight) is no board wipe by the owner's ruling (2) of 2026-12-13.
        ("Cleansing Beam", "mass_removal"),
        # legends_matter: "Legendary Humans you control have indestructible"
        # — a legendary-scoped board grant (CR 205.4).
        ("General's Enforcer", "legends_matter"),
        # spell_keyword_grant: "each instant and sorcery spell you cast has
        # replicate" (CR 702.56).
        ("Djinn Illuminatus", "spell_keyword_grant"),
        # saga_matters: "each Saga spell you cast has replicate" — a
        # Saga-type spell care (CR 715).
        ("Ian Chesterton", "saga_matters"),
        # clone_makers: "you may have Shapeshifters you control become
        # copies of that creature" (CR 707).
        ("Absorb Identity", "clone_makers"),
        # protection_grant: "Permanents you control have 'Ward—Sacrifice a
        # permanent'" (CR 702.21).
        ("Mishra, Tamer of Mak Fawa", "protection_grant"),
        # land_sacrifice_makers: "each player who controls the most lands
        # sacrifices two lands" (CR 701.21).
        ("Tectonic Hellion", "land_sacrifice_makers"),
        # graveyard_makers: the aura-reanimation shape landed — a real
        # ChangeZone(Graveyard→Battlefield, target AttachedTo) plus the
        # Enchant rewire statics (CR 303.4 / 400.7; Animate Dead).
        ("Animate Dead", "graveyard_makers"),
        # exile_matters: exile-with-counters engine (CR 406.1).
        ("Rayami, First of the Fallen", "exile_matters"),
        # base_pt_set: the tiered "gains 'When this dies, return it ...'" /
        # base-setting statics (CR 613.4b).
        ("Vincent's Limit Break", "base_pt_set"),
        # aoe_ping: Radiance tap-ping over a shared-color set (CR 115.10).
        ("Wojek Embermage", "aoe_ping"),
        # scaling_pump: "gets +1/+0 for each artifact you control"-family
        # dynamic pump (CR 107.3 / 613.4c).
        ("Cranial Ram", "scaling_pump"),
        # direct_damage: the player-reaching damage arm on a newly parsed
        # trigger chain (CR 115.4).
        ("Captain America, First Avenger", "direct_damage"),
        # (Lara Croft, Tomb Raider's attack trigger puts a discovery counter on
        # the card it exiles: no buff, so no combat_trigger_boost since ADR-0065.)
        # enchantments_matter: type-restricted top-N dig ("reveal ... put an
        # enchantment card into your hand") — the tutor/dig arm (CR 701.23).
        ("Benefaction of Rhonas", "enchantments_matter"),
        # token_copy_makers: delayed token-copy chain now parsed (CR 111.2).
        ("Moonlit Meditation", "token_copy_makers"),
        # lifegain_matters: life-total-based payoff now parsed (CR 119).
        ("Elenda, Saint of Dusk", "lifegain_matters"),
        # clue_makers: investigate/Clue arm on a newly parsed trigger
        # (CR 111.10g).
        ("No Witnesses", "clue_makers"),
        # sacrifice_outlets: Rakdos Riteknife's combined buff+grant static
        # no longer drops the granted "{T}, Sacrifice a creature:" arm —
        # the task #84 probe card (CR 613.1f layer 6 / 602.1).
        ("Rakdos Riteknife", "sacrifice_outlets"),
        # count_anthem: "attacking creatures get +1/+0 for each strife
        # counter" — a counter-scaled team anthem (CR 613.4c).
        ("Crescendo of War", "count_anthem"),
        # edict_makers: "each player ... sacrifices the pile of your choice"
        # — the SeparateIntoPiles battlefield partition (CR 701.21;
        # visible since the task #84 pile-arm descent).
        ("Make an Example", "edict_makers"),
        # dies_recursion: "When this creature dies, return it ..." granted
        # by a tiered mode now parses (CR 700.4).
        ("Breathkeeper Seraph", "dies_recursion"),
        # land_protection: the Ambush Commander mass animate also opens the
        # manland-utility read (CR 305.7).
        ("Ambush Commander", "land_protection"),
        # anthem_static: "each creature you control with a mana ability gets
        # +2/+2" — a predicate-scoped team anthem (CR 604.3; the
        # HasManaAbility predicate is a v0.23.0 tagged-shape addition).
        ("Raggadragga, Goreguts Boss", "anthem_static"),
        # extra_land_drop: Ojer Kaslem's combat-damage reveal now parses
        # through to its land-onto-battlefield arm (CR 305.1-family
        # additional-land value).
        ("Ojer Kaslem, Deepest Growth", "extra_land_drop"),
        # type_matters: Vanille's newly parsed Cleric-token line opens the
        # tribal subject (CR 205.3m); the subject-level siblings
        # (Death-Priest of Myrkul's Vampire, Mari's Mercenary) are the
        # same recovery class.
        ("Vanille, Cheerful l'Cie", "type_matters"),
    ],
)
def test_v23_bump_gain_class_pins(name, key):
    assert key in _keys(name), (name, key)


# ── task #84: corpus-diff LOSS-class negative pins (adjudicated sheds) ────────


def test_v23_bump_recall_rider_bounce_sheds():
    """Adjudicated sheds (task #84): the typed-recall rider gates of the bounce
    lane (CR 402.1 vs 404.1; since ADR-0070's "the removal lanes become labels,
    part two", ``links.labels.bounces``). Feather, the Redeemed's
    "return it to your hand at the beginning of the next end step" bounces
    the TRACKED exiled spell card of its own recursion chain — a
    spellslinger recursion engine, never a battlefield tempo bounce; Random
    Encounter's "return those creatures to their owner's hand" is the mass
    drawback rider on its own mill-reanimation burst. Both baseline
    memberships were riders mis-read as tempo; the back-reference gate
    (scoped to Graveyard-origin-ChangeZone units) sheds exactly this class
    while Rancor / Run Away Together / The Scarab God (the same target tags
    OUTSIDE a recall unit) stay members."""
    assert "bounce_tempo" not in _keys("Feather, the Redeemed")
    assert "bounce_tempo" not in _keys("Random Encounter")
    assert ("bounce_tempo", "you", "") in _idents("Run Away Together")


def test_v23_bump_graveyard_exile_blink_sheds():
    """Adjudicated sheds (task #84): a graveyard-sourced exile-and-return is
    exile-assisted REANIMATION, not a flicker of your own board (CR 400.7 —
    the object returns as a new battlefield object from the yard, there is
    no ETB-value loop of your own permanents to re-trigger). Winter,
    Cynical Opportunist's delirium exile ("exile any number of cards from
    your graveyard ... put a permanent card from among them onto the
    battlefield") and Boneyard Parley's five-card pile version both shed:
    no permanent leaves the battlefield (CR 603.6c); a genuine battlefield flicker
    (Flickerwisp) is untouched."""
    assert "blink_flicker" not in _keys("Winter, Cynical Opportunist")
    assert "blink_flicker" not in _keys("Boneyard Parley")
    assert ("blink_flicker", "you", "enabler") in _idents("Flickerwisp")


def test_v23_bump_equipped_conditional_anthem_sheds():
    """Adjudicated sheds (task #84): the ``EquippedBy``/``EnchantedBy``
    single-permanent veto in ``_is_anthem_group_filter`` (CR 301.5c /
    303.4d — an attachment sits on ONE object, so a conditional equip
    bonus is a single-creature buff, not a board anthem). Sharpened
    Pitchfork was the pre-existing baseline member of the class; True-Faith
    Censer is the v0.23.0 newly-parsed sibling the veto keeps out on the
    way in. Raggadragga's predicate-scoped TEAM anthem (HasManaAbility over
    creatures you control) still fires — the veto is attachment-specific,
    not predicate-wide."""
    assert "anthem_static" not in _keys("Sharpened Pitchfork")
    assert "anthem_static" not in _keys("True-Faith Censer")
    assert ("anthem_static", "you", "") in _idents("Raggadragga, Goreguts Boss")


# ── task #85: removal-preset lane gaps (re-measured at v0.23.0) ───────────────


def test_task85_debuff_makers_dynamic_toughness_gain():
    """Task #85 gain: ``debuff_makers``'s single-target Pump arm only read a
    FIXED negative P/T (``pump_is_negative``); a dynamic ``-X/-X`` (Variable
    or ``Quantity``/``Multiply``-scaled) never fired it, even though the
    mass ``PumpAll`` arm already had the dynamic read (:func:`negative_pt_field`).
    Cloudkill (mass, ``Quantity``/``Multiply(factor=-1, ...)`` — a v0.23.0
    "dynamic P/T pump scaling by source intensity" shape) now correctly
    fires BOTH ``mass_removal`` and ``debuff_makers`` (CR 704.5f — the
    toughness-side lethality tell)."""
    assert ("debuff_makers", "any", "") in _idents("Cloudkill")
    assert ("mass_removal", "you", "") in _idents("Cloudkill")


def test_task85_removal_qualified_destroy_bridge_gain():
    """Task #85 gain: a "target [combat-state/color]-qualified creature"
    Destroy (Smite's "Destroy target blocked creature") loses its
    ``Creature`` type_filter entirely in phase's own typed target node
    (``type_filters=[]`` — verified against phase's ``card-data-v0.23.0
    .json``, a genuine upstream parse gap). ``_qualified_destroy_target_type``
    recovers the permanent-type word straight from the ability's own raw
    English, so ``removal`` now fires (CR 701.8/701.8a)."""
    assert ("removal", "you", "") in _idents("Smite")


def test_task85_removal_qualified_destroy_bridge_land_destruction_shed():
    """Task #85 negative pin: the qualified-Destroy bridge above must NOT
    fire for a "destroy target land" spell whose structural target filter
    DID resolve (``type_filters=['Land']`` — real data, just a
    deliberately-excluded type per ``removal``'s own land_destruction
    carve-out, CR 305.6). Sinkhole's target is fully resolved structurally
    (unlike Smite's), so the bridge's "structural silence" gate must stay
    closed here — an early version of this fix over-fired on every
    land-destruction spell in the corpus by conflating "resolved to an
    excluded type" with "phase found nothing"."""
    assert "removal" not in _keys("Sinkhole")


def test_task85_removal_qualified_destroy_bridge_backreference_shed():
    """Task #85 negative pin: Rancid Earth ("Destroy target land. Threshold
    — ... instead destroy THAT land ...") has a Threshold-mode second
    ``Destroy`` targeting a typeless back-reference (``ParentTarget``, no
    core type / subtype of its own) in the SAME unit as the base "Destroy
    target land." sentence. An earlier version of the bridge's word list
    included "land" and bridged the back-reference off that shared unit
    description, producing a false ``removal`` membership for a spell that
    is land destruction in BOTH modes. "land" is excluded from
    :data:`_QUALIFIED_DESTROY_TYPE_RE`'s word list for exactly this
    reason — Rancid Earth stays a pure ``land_destruction``-family card via
    ``mass_removal``'s Threshold-mode DamageAll arm, never ``removal``."""
    assert "removal" not in _keys("Rancid Earth")


# ── task #91: ParentTargetOwner beneficiary-scope pass (CR 108.3) ────────────
#
# Some lanes stamped a chain's whole-card DOER scope "you" even when the
# actual resource lands with the OWNER of an earlier-targeted permanent, not
# the caster — "The owner of target permanent shuffles it into their
# library, then [reveals/draws/exiles/discovers]..." always chains its
# pronouns back to "the owner", never "you" (CR 108.3). Corpus-verified
# (2026-07, every commander-legal unit carrying a ParentTargetOwner
# recipient): these seven cards are the ONLY ones affected — every other
# ParentTargetOwner hit is either a "shuffle THIS card into its own owner's
# library" tuck-cycle (no lane reads it for scope at all) or a SelfRef-
# anchored "its owner" whose owner never varies with a target (Yes Man,
# Personal Securitron; Oft-Nabbed Goat — correctly untouched, no override
# fires for them).


def test_card_draw_engine_scopes_target_owner_beneficiary_any():
    """Oblation's "The owner of target nonland permanent shuffles it into
    their library, then draws two cards" — the target filter names no
    owner constraint, so the drawer could be YOU or an opponent (CR
    108.3/601.2c). Scope "any", not "you"."""
    assert ("card_draw_engine", "any", "") in _idents("Oblation")


def test_card_draw_engine_scopes_target_owner_beneficiary_opponents():
    """Deadly Cover-Up's chain roots at "exile a card from an OPPONENT's
    graveyard" (an ``Owned: Opponent`` filter) — the SAME ``ParentTargetOwner``
    "That player shuffles, then draws" is thus ALWAYS an opponent, never
    "any". Scope "opponents", not "you"."""
    assert ("card_draw_engine", "opponents", "") in _idents("Deadly Cover-Up")


def test_draw_for_each_scopes_target_owner_beneficiary_opponents():
    """Deadly Cover-Up's scaling draw ("draws a card for each card exiled
    from their hand this way") shares the SAME opponent-constrained root
    target as its card_draw_engine ident above. Scope "opponents"."""
    assert ("draw_for_each", "opponents", "") in _idents("Deadly Cover-Up")


def test_discover_makers_scopes_target_owner_beneficiary_any():
    """Zoyowa's Justice's "The owner of target artifact or creature...
    shuffles it into their library. Then that player discovers X" targets
    an unconstrained artifact-or-creature filter — the discoverer could be
    YOU or an opponent (CR 108.3/701.57). Scope "any", not "you"."""
    assert ("discover_makers", "any", "") in _idents("Zoyowa's Justice")


def test_free_cast_scopes_target_owner_beneficiary_any():
    """Audacious Swap's "The owner of target nonenchantment permanent
    shuffles it into their library, then exiles the top card...Otherwise,
    they may cast it without paying its mana cost" — every "they" chains
    back to "the owner", never the caster (CR 108.3/601.2b). Scope "any",
    not "you". Gated on a same-unit ``CastFromZone`` (reached only via a
    deep node scan — it lives on an ``else_ability`` branch, off the linear
    ``sub_ability`` chain ``unit.effects`` walks) beside a
    ``ParentTargetOwner`` recipient; every OTHER free_cast card (Beseech
    the Mirror, As Foretold, Jodah) keeps its plain "you"."""
    assert ("free_cast", "any", "") in _idents("Audacious Swap")
    assert ("free_cast", "you", "") in _idents("Beseech the Mirror")


def test_lifegain_makers_scopes_target_owner_beneficiary_any():
    """Path of Peace / Misfortune's Gain: "Destroy target creature. Its
    owner gains 4 life." targets an unconstrained "target creature" — the
    gainer could be YOU or an opponent (CR 108.3). Scope "any", not "you"."""
    assert ("lifegain_makers", "any", "") in _idents("Path of Peace")
    assert ("lifegain_makers", "any", "") in _idents("Misfortune's Gain")


def test_cheat_from_top_scopes_target_owner_beneficiary_any():
    """Chaos Warp's oracle coincidentally ALSO matches the cheat_from_top
    LOW-conf byte-mirror (a bare "reveals the top card...onto the
    battlefield" regex pair, no per-card structural check, fired ONLY by
    :func:`apply_membership_floor` — the merge-level pass; the plain
    ``_idents`` call never runs the floor) — the SAME ParentTargetOwner
    beneficiary override :func:`_cheat_into_play`'s structural arm reads
    for it applies here too. Scope "any", not "you"."""
    from mtg_utils._analysis.lanes import apply_membership_floor

    assert "cheat_from_top" not in _keys("Chaos Warp")
    record = test_card("Chaos Warp")
    out = []
    apply_membership_floor([_tree("Chaos Warp")], record, out, out.append)
    floor_sigs = [s for s in out if s.key == "cheat_from_top"]
    assert floor_sigs, "expected the cheat_from_top LOW-conf byte-mirror"
    assert all(s.scope == "any" for s in floor_sigs)


def test_target_owner_beneficiary_scope_stays_you_for_selfref_owner():
    """Negative pin: a ParentTargetOwner recipient whose unit has NO
    earlier real target filter (a SelfRef-anchored "its owner" — the
    object IS the analyzed card itself, whose owner never varies with a
    target) must NOT be swept into the override. Yes Man, Personal
    Securitron's stolen-creature-leaves-battlefield token grant and
    Oft-Nabbed Goat's own dies-trigger draw both keep scope "you"."""
    assert ("token_maker", "you", "Soldier") in _idents("Yes Man, Personal Securitron")
    assert ("card_draw_engine", "you", "") in _idents("Oft-Nabbed Goat")


# ── task #93 item 1: target_player_draws comma-gap fix ────────────────────
#
# Oblation ("The owner of target nonland permanent shuffles it into their
# library, then draws two cards.") and Deadly Cover-Up ("...That player
# shuffles, then draws a card for each card exiled from their hand this
# way.") both carry a ``ParentTargetOwner``-tagged Draw node, but the
# recipient word ("owner"/"player") and "draws" sit on OPPOSITE sides of a
# comma inside a single sentence-clause — a comma
# :data:`_TARGET_PLAYER_DRAW_PHRASE_RE`'s ``[^.,;]*?`` middle can never
# cross. Fixed by moving ``ParentTargetOwner`` out of the phrase-gated
# :data:`_TARGETED_DRAW_WIDENED_TAGS` and into the UNCONDITIONAL
# :data:`_TARGETED_DRAW_TAGS` set: a full commander-legal corpus census of
# every ``ParentTargetOwner``-tagged Draw node (32,521 cards) turns up
# exactly 4 hits, whole population, 0 bleed false positives, so no
# phrase-gate is needed to guard it (unlike ``Typed``/
# ``ParentTargetController``/``TriggeringPlayer``, whose bleed risk is
# corpus-demonstrated by Price of Freedom/Cleansing Wildfire/Geomancer's
# Gambit).
def test_target_player_draws_admits_comma_separated_owner_oblation():
    """Oblation's "shuffles it into their library, then draws two cards"
    — the comma the phrase gate couldn't cross no longer blocks
    admission; ``ParentTargetOwner`` is now unconditional."""
    assert ("target_player_draws", "any", "") in _idents("Oblation")


def test_target_player_draws_admits_comma_separated_owner_deadly_cover_up():
    """Deadly Cover-Up's "That player shuffles, then draws a card for
    each card exiled..." — same comma-gap shape, now admitted."""
    assert ("target_player_draws", "any", "") in _idents("Deadly Cover-Up")


# ── task #93 item 2: Pharika / Funeral Pyre token_maker (membership +
#    scope decided together) ──────────────────────────────────────────────
#
# "Exile target [creature] card from a graveyard. Its owner creates a
# token." tags the Token's recipient ``ParentTargetOwner`` off an
# UNCONSTRAINED root target filter (you may legally target your own
# graveyard, CR 601.2c) — a genuine, choosable token-maker build-around,
# not a directed opponent gift (contrast Hunted Dragon's
# ``Typed``/``Opponent`` maker, which stays excluded). ``token_maker``'s
# own membership gate reads ``concept.scope``, which ``_effect_scope``
# silently defaults to "you" for this unhandled tag — so a general
# ``ParentTargetOwner`` scope fix (task #91) would have flipped the
# scope away from "you" and DROPPED both cards unless the gate learned
# the same beneficiary read. Fixed together: the gate now resolves the
# REAL beneficiary scope via :func:`_target_owner_beneficiary_scope`
# before checking membership, admits "any" (never "opponents" — no
# commander-legal token_maker case constrains the filter to an
# opponent), and fires the signal's own scope as "any" instead of the
# hardcoded "you".
def test_token_maker_scopes_target_owner_beneficiary_any_pharika():
    assert ("token_maker", "any", "Snake") in _idents("Pharika, God of Affliction")


def test_token_maker_scopes_target_owner_beneficiary_any_funeral_pyre():
    assert ("token_maker", "any", "Spirit") in _idents("Funeral Pyre")


# ── task #np_roles: single_target_neutralize — the Darksteel Mutation class ──
# The base-P/T-overwrite neutralize Aura (CR 613.4b layer 7b): an
# EnchantedBy-affected static whose SetPower value is <= 1, or that sets the
# object's card types without Creature (CR 205.1a). Deliberately its
# own narrow key — CR 611.2 keeps "neutralizes" distinct from "removes"
# (the pacify_makers boundary), and a pacify lock (CantAttack-family modes,
# CR 508.1a/509.1b) is a different mechanic from a layer-7b characteristic
# overwrite. base_pt_set keeps co-firing as the broad P/T-SET toolbox lane.


def test_single_target_neutralize_fires_for_darksteel_mutation():
    idents = _idents("Darksteel Mutation")
    assert ("single_target_neutralize", "you", "") in idents
    # the broad toolbox lane keeps co-firing — subset serve, not a split-off
    assert ("base_pt_set", "any", "") in idents


def test_single_target_neutralize_fires_for_lignify():
    """Lignify's 0/4 Treefolk lock fires on POWER (the neutralize tell —
    the threat stops attacking); the 4 toughness is irrelevant."""
    assert ("single_target_neutralize", "you", "") in _idents("Lignify")


@pytest.mark.parametrize(
    "name", ["Song of the Dryads", "Imprisoned in the Moon", "Minimus Containment"]
)
def test_single_target_neutralize_fires_for_a_type_set_without_creature(name):
    """An Aura that makes the enchanted permanent a land or a Treasure: the new
    card type replaces the old (CR 205.1a), so it is no creature at all."""
    assert ("single_target_neutralize", "you", "") in _idents(name)


def test_single_target_neutralize_takes_kenriths_transformation():
    """Kenrith's Transformation strips every ability and leaves a vanilla 3/3
    Elk: a Pacifism-style Aura the interaction row counts (Dan's ruling of
    2026-11-28 on hand-written Auras, applied 2026-11-29)."""
    assert "single_target_neutralize" in _keys("Kenrith's Transformation")


def test_single_target_neutralize_excludes_compensating_auras():
    """A buff wearing the same EnchantedBy set_pt site shape never fires:
    Burden of Proof pays its target back (+2/+2 while it's your Detective),
    Awakened Awareness stacks X +1/+1 counters on the enchanted permanent —
    both vetoed by _neutralize_aura_compensates (the
    _pacify_aura_compensates boundary re-cut for base-P/T sets; AddKeyword
    deliberately does NOT veto, since Darksteel Mutation's indestructible /
    Deep Freeze's defender are part of the lock, not compensation)."""
    assert "single_target_neutralize" not in _keys("Burden of Proof")
    assert "single_target_neutralize" not in _keys("Awakened Awareness")


# ── task #96: type_changers — mass creature-type changers (ADR-0040) ─────────
# The lane reads non-CDA static defs whose affected is a mass Typed filter
# (CR 109.2: bare "creatures you control" = battlefield permanents) with a
# creature-type-adding modification. Subjects: "" = the chosen type
# (AddChosenSubtype kind=CreatureType), "all" = every creature type
# (AddAllCreatureTypes), "<Type>" = a fixed subtype (AddSubtype through the
# _subtypes vocabulary gate). Attached single-recipient statics (EquippedBy /
# EnchantedBy — the ATTACHED_OBJECT_PREDICATES shapes) are excluded per ADR-0040
# ("single-target excluded"); a changeling's own type is a CDA (CR 702.73a /
# 604.3 — membership, not a changer). Zone reach is modeled from v1: the
# "The same is true for creature spells you control..." rider (CR 109.2's
# "card"/zone words) adds type_changers_all_zones + type_changers_graveyard
# via a ledgered bridge (phase parses the rider as Unimplemented), and Ashes
# of the Fallen's graveyard static (a phase static-parser failure) fires
# type_changers_graveyard alone.


def test_type_changers_fires_for_xenograft_battlefield_only():
    idents = _idents("Xenograft")
    assert ("type_changers", "you", "") in idents
    assert "type_changers_all_zones" not in _keys("Xenograft")
    assert "type_changers_graveyard" not in _keys("Xenograft")


def test_type_changers_fires_for_hivestone_fixed_subtype():
    assert ("type_changers", "you", "Sliver") in _idents("Hivestone")


@pytest.mark.parametrize(
    ("name", "subject"),
    [
        ("Graaz, Unstoppable Juggernaut", "Juggernaut"),
        ("Mephidross Vampire", "Vampire"),
        ("Roshan, Hidden Magister", "Assassin"),
        ("March of the World Ooze", "Ooze"),
        ("Valentina Allegra de Fontaine", "Hero"),
        ("Laughing Jasper Flint", "Mercenary"),
        ("Sigarda's Summons", "Angel"),
    ],
)
def test_type_changers_fixed_subtype_cases(name, subject):
    assert ("type_changers", "you", subject) in _idents(name)


def test_type_changers_each_scope_for_kudo():
    # "Other creatures" (no controller filter, an Another predicate, not an
    # attach shape) is an each-scope mass changer — it turns YOUR creatures
    # into Bears too, so it still serves your tribal payoffs.
    assert ("type_changers", "each", "Bear") in _idents("Kudo, King Among Bears")


def test_type_changers_omo_counter_gated_every_type():
    # Omo's everything-counter gate narrows the recipients, and "Each nonland
    # creature with an everything counter" carries NO controller filter — the
    # static is symmetric (any controller), so each-scope, like Kudo.
    assert ("type_changers", "each", "all") in _idents("Omo, Queen of Vesuva")


@pytest.mark.parametrize(
    "name",
    [
        "Conspiracy",
        "Arcane Adaptation",
        "Leyline of Transformation",
        "Rukarumel, Biologist",
    ],
)
def test_type_changers_same_is_true_rider_adds_zone_keys(name):
    # The rider reaches spells on the stack and cards in hand/library/
    # graveyard (CR 109.2's "card" wording), so these emit all three keys.
    idents = _idents(name)
    assert ("type_changers", "you", "") in idents
    assert ("type_changers_all_zones", "you", "") in idents
    assert ("type_changers_graveyard", "you", "") in idents


def test_type_changers_roshan_same_is_true_rider_fixed_subtype():
    # ADR-0040 Fix 2: Roshan's rider ("The same is true for creature spells
    # you control and creature cards you own that aren't on the
    # battlefield.") sits on a FIXED-subtype static (AddSubtype "Assassin"),
    # not a chosen-type rider — phase folds the WHOLE rider sentence into
    # the AddSubtype static's own ``description`` field (no Unimplemented
    # residue at all), so the bridge match must ALSO scan static-def
    # descriptions (``_tc_typed_statics``), not only Unimplemented ones.
    # Subject "Assassin" rides the same static's read on all 3 keys.
    idents = _idents("Roshan, Hidden Magister")
    assert ("type_changers", "you", "Assassin") in idents
    assert ("type_changers_all_zones", "you", "Assassin") in idents
    assert ("type_changers_graveyard", "you", "Assassin") in idents


def test_type_changers_maskwood_nexus_every_type_all_zones():
    idents = _idents("Maskwood Nexus")
    assert ("type_changers", "you", "all") in idents
    assert ("type_changers_all_zones", "you", "all") in idents
    assert ("type_changers_graveyard", "you", "all") in idents


def test_type_changers_ashes_of_the_fallen_graveyard_only():
    # "Each creature card in your graveyard" (CR 109.2: "card" + a named
    # zone) never touches the battlefield: the graveyard key alone. Phase
    # structures the line since v0.28.0 as an ``InAnyZone: [Graveyard]`` +
    # ``Owned: You`` affected — a pure structural read (the former
    # upstream_parse_failure bridge retired at the v0.35.2 bump); scope
    # "you" rides the Owned controller (CR 108.3).
    idents = _idents("Ashes of the Fallen")
    assert ("type_changers_graveyard", "you", "") in idents
    assert "type_changers" not in _keys("Ashes of the Fallen")
    assert "type_changers_all_zones" not in _keys("Ashes of the Fallen")


@pytest.mark.parametrize(
    "name",
    [
        # changeling CDA (CR 702.73a/604.3): its own type, not a changer
        "Taurean Mauler",
        # self-add + counter anthem: the chosen type lands on ITSELF
        "Adaptive Automaton",
        "Metallic Mimic",
        # attached single recipient (EquippedBy / EnchantedBy shapes)
        "Amorphous Axe",
        "Blade of the Oni",
        "Coerced to Kill",
        "Psychic Paper",
        "Zoetic Glyph",
        # opponent-side mass change is removal-shaped, not tribal-serving
        "Dismiss into Dream",
        # ADR-0040 Fix 1: controller "TargetPlayer" (not You/Opponent/None)
        # is the SAME removal shape — "each creature target player controls
        # loses all abilities and becomes a blue Frog" (RemoveAllAbilities +
        # SetPower/SetToughness alongside the AddSubtype) is a one-shot
        # polymorph, never a tribal mass-grant serving YOUR board.
        "Polymorphist's Jest",
        # non-creature-type payloads (Forest = a LAND type; BasicLandType)
        "Ashaya, Soul of the Wild",
        "Realmwright",
        # (Trickery Charm's single-target "creature type of your choice" mode
        # is ``type_changers|any|`` since Phase D — test_lane_gaps_anthems_core;
        # the tribal serves read scopes you / each only.)
    ],
)
def test_type_changers_excludes(name):
    assert "type_changers" not in _keys(name)
    assert "type_changers_all_zones" not in _keys(name)
    assert "type_changers_graveyard" not in _keys(name)


# ── task #96: extract_grant_payloads — the grant-payload structured read ─────
# ADR-0040 prerequisite: "the grant payload must be surfaced by the crosswalk
# before any quality read". A GrantPayload carries WHAT a static mass-grant
# confers (the AddKeyword the type_matters lane deliberately drops at
# tree_synthesis' static-def read), for the value layer (#97/#98/#100) —
# never a Signal (emission stays strict; recipients never emit the granted
# ability).


def test_grant_payloads_bonescythe_double_strike():
    from mtg_utils._analysis.lanes import extract_grant_payloads

    pays = extract_grant_payloads(_tree("Bonescythe Sliver"))
    assert [(p.keyword, p.scope, p.subject) for p in pays] == [
        ("double strike", "you", ("creature", "sliver"))
    ]
    assert "double strike" in pays[0].raw.lower()


def test_grant_payloads_first_slivers_chosen_exalted():
    from mtg_utils._analysis.lanes import extract_grant_payloads

    pays = extract_grant_payloads(_tree("First Sliver's Chosen"))
    assert [(p.keyword, p.scope, p.subject) for p in pays] == [
        ("exalted", "you", ("creature", "sliver"))
    ]


def test_grant_payloads_absolute_grace_each_scope_mirrorvariant():
    # "All creatures have protection from black": no controller filter (an
    # each-scope grant) and a MirrorVariant-wrapped keyword that must
    # normalize to its key name.
    from mtg_utils._analysis.lanes import extract_grant_payloads

    pays = extract_grant_payloads(_tree("Absolute Grace"))
    assert [(p.keyword, p.scope, p.subject) for p in pays] == [
        ("protection", "each", ("creature",))
    ]


def test_grant_payloads_empty_for_a_type_changer():
    # Xenograft adds a TYPE, not an ability — no AddKeyword, no payload.
    from mtg_utils._analysis.lanes import extract_grant_payloads

    assert extract_grant_payloads(_tree("Xenograft")) == ()


def test_grant_payloads_ability_grants_carry_kind_and_raw():
    # ADR-0040 §2 (task #97): a granted ACTIVATED ability (Scuttling Sliver's
    # untap, CR 113.3b) is a real grant payload — kind "ability", no keyword.
    # Dan's Q2 adjudication: Scuttling Sliver is not a correct cut.
    from mtg_utils._analysis.lanes import extract_grant_payloads

    pays = extract_grant_payloads(_tree("Scuttling Sliver"))
    assert [(p.kind, p.keyword, p.scope, p.subject) for p in pays] == [
        ("ability", "", "you", ("creature", "sliver"))
    ]
    assert "untap" in pays[0].raw.lower()


def test_grant_payloads_bladeback_hellbent_condition_survives_in_raw():
    # The hellbent gate (the ADR-0040 §2 observed mislead) must be readable
    # off the payload so the quality predicate can demote it.
    from mtg_utils._analysis.lanes import extract_grant_payloads

    pays = extract_grant_payloads(_tree("Bladeback Sliver"))
    assert [(p.kind, p.scope, p.subject) for p in pays] == [
        ("ability", "you", ("creature", "sliver"))
    ]
    assert "no cards in hand" in pays[0].raw.lower()


def test_grant_payloads_exclude_attached_single_recipients():
    # "Equipped creature … has flying" grants to ONE creature — never a mass
    # Granter payload (the type_changers attach-exclusion, same shapes).
    from mtg_utils._analysis.lanes import extract_grant_payloads

    assert extract_grant_payloads(_tree("Raven Wings")) == ()


def test_grant_payloads_keyword_kind_default():
    from mtg_utils._analysis.lanes import extract_grant_payloads

    pays = extract_grant_payloads(_tree("Lancer Sliver"))
    assert [(p.kind, p.keyword) for p in pays] == [("keyword", "first strike")]


def test_grant_payloads_outlast_parameterized_keyword():
    from mtg_utils._analysis.lanes import extract_grant_payloads

    pays = extract_grant_payloads(_tree("Enduring Sliver"))
    assert [(p.kind, p.keyword) for p in pays] == [("keyword", "outlast")]


# ── verified-review Fix 3: stat-boost payloads (kind="anthem") ──────────────
# Goblin King's static parses [AddPower(1), AddToughness(1),
# AddKeyword(Landwalk)] — the payload read saw only the landwalk keyword and
# graded the card table-weak, condemning the anthem itself. An AddPower/
# AddToughness pair on a qualifying mass static is its own payload (kind
# "anthem", keyword "" — no table row grades a raw stat number), one per
# static (deduped) regardless of whether both mods are present.


def test_grant_payloads_goblin_king_emits_anthem_alongside_landwalk():
    from mtg_utils._analysis.lanes import extract_grant_payloads

    pays = extract_grant_payloads(_tree("Goblin King"))
    kinds = [(p.kind, p.keyword) for p in pays]
    assert ("anthem", "") in kinds
    assert ("keyword", "landwalk") in kinds
    # One anthem payload per static, not one per AddPower/AddToughness mod.
    assert kinds.count(("anthem", "")) == 1


def test_grant_payloads_goblin_king_grades_solid_via_anthem():
    # The anthem IS the card's value; the table-weak landwalk keyword must
    # never be the sole grade once the +1/+1 payload is surfaced.
    from mtg_utils._analysis.lanes import extract_grant_payloads
    from mtg_utils._tuner.ability_quality import grant_grade

    pays = extract_grant_payloads(_tree("Goblin King"))
    assert grant_grade(pays) == "solid"


def test_grant_payloads_enduring_sliver_still_grades_weak():
    # A pure weak-keyword granter (no AddPower/AddToughness mod) must NOT
    # pick up a phantom anthem payload from the anthem arm.
    from mtg_utils._analysis.lanes import extract_grant_payloads
    from mtg_utils._tuner.ability_quality import grant_grade

    pays = extract_grant_payloads(_tree("Enduring Sliver"))
    assert "anthem" not in [p.kind for p in pays]
    assert grant_grade(pays) == "weak"


# ── verified-review Fix 4: hostile/combat-relation recipients excluded ──────
# Alms Beast ("Creatures blocking or blocked by this creature have
# lifelink.") is a DRAWBACK gifting your OPPONENTS' blockers lifelink too —
# its affected filter carries a CombatRelation(BlockingOrBlockedBy)
# predicate, not a controller-scoped mass grant. Excluded the same way the
# EquippedBy/EnchantedBy attach predicates are (ATTACHED_OBJECT_PREDICATES).


def test_grant_payloads_exclude_combat_relation_recipients():
    from mtg_utils._analysis.lanes import extract_grant_payloads

    assert extract_grant_payloads(_tree("Alms Beast")) == ()


# ── verified-review Fix 5: Mirror Entity's granted changeling ───────────────
# "{X}: ... creatures you control ... gain all creature types" is a
# CONFERRED static (nested inside the {X} activated ability's effect, not
# the card's top-level static_abilities) that phase encodes as
# AddKeyword(Changeling) rather than AddAllCreatureTypes — CR 702.73a:
# changeling grants every creature type, the exact "all" shape
# AddAllCreatureTypes already serves for Maskwood Nexus.


def test_type_changers_mirror_entity_granted_changeling():
    idents = _idents("Mirror Entity")
    assert ("type_changers", "you", "all") in idents


@pytest.mark.parametrize(
    ("name", "subject"),
    [("Mockingbird", "Bird"), ("Phantasmal Image", "Illusion")],
)
def test_copy_exception_type_grant_is_not_a_tribal_payoff(name, subject):
    # "enter as a copy of ... except it's a Bird in addition to its other
    # types" is a SELF-directed copy exception (CR 707.9d — it modifies the
    # copy's own characteristics): membership, never a kindred payoff. The
    # bucket-B type-grant mirror captured it as HIGH-confidence type_matters,
    # which fed the emerging-tribal payoff gate a phantom Bird payoff on the
    # Sliver benchmark. The type-line membership floor may still emit the
    # subject at LOW confidence (it IS a Bird) — the payoff gate ignores LOW.
    high = {
        (s.key, s.scope, s.subject)
        for s in extract_crosswalk_signals(_tree(name), keywords=_kw(name))
        if s.confidence == "high"
    }
    assert ("type_matters", "you", subject) not in high


def _synth_type_changer_tree(properties):
    # A hand-built static def (the _ir()-style narrow structural harness):
    # today NO phase parse carries zone properties on a type-adding static —
    # the rider text is Unimplemented and rides the bridges — so the
    # structural zone routing is pinned synthetically until a phase bump
    # retires them (the bridges' own todo).
    from types import SimpleNamespace

    from mtg_utils._card_ir.mirror.generated import (
        S_static_abilities,
        T_affected__Typed,
        T_modifications__AddChosenSubtype,
    )
    from mtg_utils._card_ir.mirror.runtime import MISSING

    static = S_static_abilities(
        active_zones=MISSING,
        affected_zone=MISSING,
        characteristic_defining=False,
        condition=MISSING,
        effect_zone=MISSING,
        mode="Continuous",
        affected=T_affected__Typed(
            controller="You",
            type_filters=["Creature"],
            properties=list(properties),
        ),
        modifications=[T_modifications__AddChosenSubtype(kind="CreatureType")],
        description="synthetic zone-reach static",
    )
    unit = SimpleNamespace(node=static, iter_concepts=list)
    return SimpleNamespace(
        name="Synth Changer", oracle="", units=[unit], iter_concepts=list
    )


def test_type_changers_structural_graveyard_zone_routes_to_graveyard_key():
    # When phase structures a graveyard-only changer (InZone Graveyard on the
    # affected — the Ashes of the Fallen shape, CR 109.2), the lane must key
    # it graveyard, NOT battlefield: the bridges' retirement path depends on
    # the structural read routing zones honestly.
    from mtg_utils._analysis.lanes import _type_changers
    from mtg_utils._card_ir.mirror.generated import T_properties__InZone

    tree = _synth_type_changer_tree([T_properties__InZone(zone="Graveyard")])
    idents = {(s.key, s.scope, s.subject) for s in _type_changers(tree)}
    assert ("type_changers_graveyard", "you", "") in idents
    assert all(k != "type_changers" for k, _, _ in idents)


def test_type_changers_structural_inanyzone_routes_to_all_keys():
    from mtg_utils._analysis.lanes import _type_changers
    from mtg_utils._card_ir.mirror.generated import T_properties__InAnyZone

    tree = _synth_type_changer_tree([T_properties__InAnyZone(zones=[])])
    keys = {s.key for s in _type_changers(tree)}
    assert keys == {
        "type_changers",
        "type_changers_all_zones",
        "type_changers_graveyard",
    }


# ── task B-1: chosen_type_matters — wildcard tribal payoffs (2026-07-16) ─────
# Cards that choose a creature type as they enter (CR 614.12 — the Voice of
# All as-enters replacement choice shape) and then PAY OFF the chosen type:
# Door of Destinies, Kindred Discovery, Herald's Horn, Urza's Incubator. The
# subject is chosen at runtime, so the payoff serves WHATEVER tribe the deck
# is — every per-subject tribal spec picks these up via the serve-side
# signal_idents arm (a Sliver deck wants Herald's Horn exactly as a Goblin
# deck does).
#
# The lane keys on the PAYOFF SITES that reference the choice (the
# IsChosenCreatureType / IsChosenCardType filter properties), never on the
# Choose replacement itself (punishers like Engineered Plague choose too).
# Three arms: a marked Continuous static with a non-negative payload (Door's
# dynamic anthem; Plague Engineer's Opponent-controller -1/-1 is out), a
# ModifyCost Reduce whose spell_filter is marked (Herald's Horn "you",
# Urza's Incubator symmetric → "each"), and a trigger whose valid_card is
# marked (Kindred Discovery; Species Specialist's any-player dies-trigger →
# "each"). A DoubleTriggers static with marked affected (Roaming Throne) is
# the one non-Continuous static mode admitted. Type-GRANTS (Xenograft's
# AddChosenSubtype — CR 613.1d layer 4) stay type_changers-only: granting
# membership is the enabler side, referencing the choice is the payoff side.


def test_chosen_type_matters_fires_for_the_four_exemplars():
    assert ("chosen_type_matters", "you", "") in _idents("Door of Destinies")
    assert ("chosen_type_matters", "you", "") in _idents("Kindred Discovery")
    assert ("chosen_type_matters", "you", "") in _idents("Herald's Horn")
    # Urza's Incubator's discount is symmetric (affected controller null).
    assert ("chosen_type_matters", "each", "") in _idents("Urza's Incubator")


@pytest.mark.parametrize(
    ("name", "scope"),
    [
        # Marked lord static — keeps its type_matters membership separately.
        ("Adaptive Automaton", "you"),
        # Adjudicated serve: Fear grant to the chosen type, positive payload.
        ("Cover of Darkness", "each"),
        # DoubleTriggers static with marked affected.
        ("Roaming Throne", "you"),
        # Any-player chosen-type dies-trigger (valid_card controller null).
        ("Species Specialist", "each"),
        ("Vanquisher's Banner", "you"),
    ],
)
def test_chosen_type_matters_wider_members(name, scope):
    assert ("chosen_type_matters", scope, "") in _idents(name)


@pytest.mark.parametrize(
    "name",
    [
        # Punisher: -1/-1 to the chosen type (phase drops the marker today;
        # the valence gate excludes it even once phase structures it).
        "Engineered Plague",
        # Punisher: marked affected but mode CantUntap (mode allowlist).
        "An-Zerrin Ruins",
        # Punisher: Opponent-controller marked static, -1/-1 payload.
        "Plague Engineer",
        # Punisher: one-shot DestroyAll whose target carries the marker.
        "Tsabo's Decree",
        # Chooses a NAME (CardName), payoff is protection — no marker.
        "Runed Halo",
        # Type-GRANT (AddChosenSubtype) — type_changers' side of the
        # boundary, membership not payoff.
        "Xenograft",
        # A card-type choice (CR 205.2a) or a land-type one is no creature
        # type: the chosen-type discount serves no tribe.
        "Cloud Key",
        "Umori, the Collector",
        "Shimmer",
    ],
)
def test_chosen_type_matters_excludes(name):
    assert "chosen_type_matters" not in _keys(name)


# ── task B-2: damage_for_each — board-count damage (2026-07-16 study) ────────
# One-shot damage that SCALES with your own board: DealDamage whose amount is
# an ObjectCount over creatures you control (Mob Justice, Outnumber) or a
# vocabulary subtype you control (Goblin War Strike, Scourge of Valkas) — the
# go-wide deck's reach/finisher read, previously invisible (the damage looked
# flat). The count is game information determined on resolution (CR 608.2h:
# "such as the number of creatures on the battlefield"), which is exactly why
# a wide board turns these into finishers. X-cost damage stays out: X is a
# mana choice fixed at announcement (CR 107.3b / 601.2b), mana_amplifier
# territory, not a board read (Comet Storm, Crackle with Power).
#
# Gates: amount → (Multiply?) Ref → ObjectCount only (Crater's Claws' count
# lives in its Ferocious condition, not the amount — no fire); counted filter
# controller You only (Chain Reaction / Gempalm Incinerator count everyone's);
# the "that player controls" mis-parse guard (phase stamps controller You on
# Jovial Evil / Wing Storm's opponent-board counts); subjects through the
# _subtypes vocabulary gate. Scope: "opponents" when the damage reaches a
# player (reach/finisher), "any" for a creature-only bite (board-scaled
# removal). Burn at the Stake / Superior Numbers ride the recovered-node
# (recovered_by == "damage") text arm — phase parses their whole effect as
# Unimplemented residue.


def test_damage_for_each_fires_for_generic_creature_counts():
    assert ("damage_for_each", "opponents", "") in _idents("Mob Justice")
    assert ("damage_for_each", "opponents", "") in _idents("Massive Raid")
    # Creature-only bite: board-scaled removal, not player reach.
    assert ("damage_for_each", "any", "") in _idents("Outnumber")


@pytest.mark.parametrize(
    ("name", "scope", "subject"),
    [
        # Subtype-only counted filter (no Creature core) through the vocab gate.
        ("Goblin War Strike", "opponents", "Goblin"),
        # Trigger-site node (triggers[0].execute.effect), Dragon count.
        ("Scourge of Valkas", "opponents", "Dragon"),
        # ETB trigger, Human count.
        ("Kessig Malcontents", "opponents", "Human"),
        # Multiply wrapper (x2) over the count — ref_count_filter unwraps it.
        ("Thraben Charm", "any", ""),
    ],
)
def test_damage_for_each_typed_cases(name, scope, subject):
    assert ("damage_for_each", scope, subject) in _idents(name)


def test_damage_for_each_recovered_residue_arm():
    # Phase parses both whole effects as Unimplemented; the recovered
    # deal_damage node (recovered_by="damage") carries the raw text.
    assert ("damage_for_each", "opponents", "") in _idents("Burn at the Stake")
    assert ("damage_for_each", "any", "") in _idents("Superior Numbers")


@pytest.mark.parametrize(
    "name",
    [
        # X-mana scaling (CR 107.3b), Unimplemented — not a board count.
        "Crackle with Power",
        # Variable X amount — announcement-fixed mana, not ObjectCount.
        "Comet Storm",
        # Flat Fixed amounts.
        "Fiery Confluence",
        # Its ObjectCount lives in the Ferocious condition, never the amount.
        "Crater's Claws",
        # Symmetric count (controller None) — everyone's creatures.
        "Chain Reaction",
        # All-Goblins count (controller None).
        "Gempalm Incinerator",
        # "that player controls" mis-parse guard (phase stamps You).
        "Wing Storm",
        "Jovial Evil",
    ],
)
def test_damage_for_each_excludes(name):
    assert "damage_for_each" not in _keys(name)


# ── task B-3: keep_n_wrath — choose-N-keep-the-rest board resets ─────────────
# "Each player chooses N permanents, then sacrifices the rest" (Single Combat,
# Cataclysm, Tragic Arrogance) — DISJOINT from edict_makers: an edict forces
# the CR 701.21a fresh sacrifice choice (player picks which permanent to lose,
# Grave Pact); a keep-N wrath inverts it (player picks which to KEEP, the rest
# go). A voltron deck WANTS keep-N wraths — the one big threat is exactly what
# you keep — while it fears nothing from them, so conflating the two poisoned
# both reads. Two structural shapes at phase v0.23.0: the first-class
# ChooseAndSacrificeRest node (Cataclysm class, corpus-censused 8 cards) and
# the TargetOnly choose → Sacrifice/Destroy over a TrackedSet back-reference
# (Single Combat class). A TrackedSet target is never an edict (the choice is
# already made) — _edict_makers now vetoes it. DestroyAll(TrackedSet) stays
# mass_removal's destroy-the-CHOSEN arm (Druid of Purification). The
# Unimplemented-choose members (Duneblast, Stick Together, Mount Doom) ride a
# ledgered bridge with an "at random" veto (Last One Standing keeps no chosen
# threat — the keep is random, excluded).


@pytest.mark.parametrize(
    "name",
    [
        "Single Combat",
        "Cataclysm",
        "Tragic Arrogance",
        # Destroy-verb TrackedSet arm; the card is signal-invisible today.
        "Divine Reckoning",
        "Razia's Purification",
        "Covetous Elegy",
        "Slaughter the Strong",
        # Graduated off the keep_n_wrath_unimplemented_choose bridge at phase
        # v0.94.0: a first-class ChooseAndSacrificeRest node now.
        "Promise of Loyalty",
    ],
)
def test_keep_n_wrath_fires_each(name):
    assert ("keep_n_wrath", "each", "") in _idents(name)


def test_keep_n_wrath_one_sided_opponents():
    # "each opponent chooses N, sacrifices the rest" while your board is
    # untouched — the trigger's OnlyDuringOpponentsTurn constraint carries
    # the scope (Archfiend of Depravity).
    assert ("keep_n_wrath", "opponents", "") in _idents("Archfiend of Depravity")


@pytest.mark.parametrize(
    "name",
    [
        # phase v0.94.0 moved this onto ChooseAndSacrificeRest; the Opponent
        # player_scope rides the owning wrapper, not the node.
        "No One Will Hear Your Cries",
        # The -9 / -4 loyalty abilities carried an Opponent player_scope all along, but the
        # ChooseAndSacrificeRest arm used to fire "each" unconditionally.
        "Liliana, Dreadhorde General",
        "Ajani, Nacatl Avenger",
    ],
)
def test_keep_n_wrath_choose_and_sacrifice_rest_one_sided(name):
    idents = _idents(name)
    assert ("keep_n_wrath", "opponents", "") in idents
    assert ("keep_n_wrath", "each", "") not in idents


def test_keep_n_wrath_bridge_serves_unimplemented_choose_members():
    # Phase parses the choose step as Unimplemented residue; the ledgered
    # bridge (gap: no structural TargetOnly→TrackedSet chain landed) serves
    # them until phase promotes the grammar.
    assert ("keep_n_wrath", "each", "") in _idents("Duneblast")
    assert ("keep_n_wrath", "each", "") in _idents("Stick Together")


def test_keep_n_wrath_random_keep_is_vetoed():
    # Last One Standing keeps a RANDOM creature — the chooser can't protect
    # the voltron threat, so the keep-N serve story doesn't apply.
    assert "keep_n_wrath" not in _keys("Last One Standing")


@pytest.mark.parametrize(
    "name",
    [
        # Sac-the-chosen (fresh multi-target, no keep): not a board reset.
        "Incriminate",
        # Edicts: fresh CR 701.21a choice, edict_makers' lane.
        "Grave Pact",
        "Fleshbag Marauder",
        "Smokestack",
        # Plain wrath: DestroyAll(Typed), mass_removal's lane.
        "Wrath of God",
        # Destroy-the-CHOSEN (DestroyAll over the TrackedSet; choose filter is
        # also controller Opponent — you pick what you DON'T control).
        "Druid of Purification",
        # Sac-the-chosen with an Unimplemented "for" choose step.
        "Vaevictis Asmadi, the Dire",
        # Edict + instead-rider: its TrackedSet sac back-refs its OWN first
        # fresh sacrifice, which keeps firing edict_makers.
        "Gideon's Triumph",
        # Land resets: the choose core is Land (or parses bare) — a mass
        # land-denial read, not a creature-board reset.
        "Planetary Annihilation",
        # "Sacrifices all other creatures" — no choice at all.
        "Bringer of the Last Gift",
    ],
)
def test_keep_n_wrath_excludes(name):
    assert "keep_n_wrath" not in _keys(name)


def test_keep_n_wrath_members_shed_their_false_edict_fire():
    # The disjointness repair: a TrackedSet back-reference is a choice already
    # made, never the fresh choice an edict forces (CR 701.21a).
    for name in ("Single Combat", "Razia's Purification", "Covetous Elegy"):
        assert "edict_makers" not in _keys(name), name


def test_keep_n_wrath_veto_keeps_real_edicts_intact():
    # Retention pins: the veto sheds ONLY TrackedSet back-references.
    assert ("edict_makers", "opponents", "") in _idents("Grave Pact")
    assert ("edict_makers", "opponents", "") in _idents("Gideon's Triumph")
    assert ("edict_makers", "each", "") in _idents("Fleshbag Marauder")
    assert ("edict_makers", "each", "") in _idents("Smokestack")


def test_keep_n_wrath_cataclysm_keeps_its_mass_removal_fire():
    # Adjudicated overlap: a keep-N IS also a wipe — dual-key is correct.
    assert ("keep_n_wrath", "each", "") in _idents("Cataclysm")
    assert ("mass_removal", "you", "") in _idents("Cataclysm")


# ── task B-4: spell_redirect — the structural ChangeTargets(Spell) doer ──────
# Redirect instruments (Wild Ricochet, Deflecting Swat, Bolt Bend) change the
# targets of the ORIGINAL spell on the stack (CR 115.7a/b) — fizzle
# protection and political blowouts. They were invisible: the existing
# target_redirect key is the PAYOFF side (Shapers' Sanctuary's
# becomes-target draw), and no structural doer arm existed, so Bolt Bend
# emitted only power_matters and Misdirection emitted nothing. Doer/payoff
# keys split per the counter_control / spell_copy_makers precedent.
#
# The boundary: copy-with-new-targets (Fork, Twincast) retargets only the
# COPY (CR 707.10c) — the original still resolves at its owner's chosen
# targets, so there is no fizzle-protection value; that stays
# spell_copy_makers. Structurally exact: Fork carries retarget as a FIELD on
# its CopySpell node, never a ChangeTargets node. Wild Ricochet fires BOTH
# lanes — its ChangeTargets node redirects the original AND its CopySpell
# sub-ability copies (each read on its own node). Gain-control-then-retarget
# follow-ons (Commandeer's ParentTarget) carry no stack leaf in the
# ChangeTargets target, but a unit that gains control of a stack spell is a
# thief, and the thieves count (Dan, 2026-10-08). An ability redirect counts too
# (CR 115.7: "change the target(s) of a spell or ability" — Reroute).


@pytest.mark.parametrize(
    "name",
    [
        "Wild Ricochet",
        "Deflecting Swat",
        "Bolt Bend",
        "Reroute",
        "Wyll's Reversal",  # nested in its d20 table
        # Spell thieves (Commandeer's ruling: "After Commandeer resolves, you
        # control the targeted spell"), Dan 2026-10-08.
        "Commandeer",
        "Aethersnatch",
        "Perplexing Chimera",
        "Invert Polarity",
    ],
)
def test_spell_redirect_fires_for_stack_spell_changetargets(name):
    assert ("spell_redirect", "you", "") in _idents(name)


def test_wild_ricochet_fires_both_redirect_and_copy_lanes():
    idents = _idents("Wild Ricochet")
    assert ("spell_redirect", "you", "") in idents
    assert ("spell_copy_makers", "you", "") in idents


@pytest.mark.parametrize(
    "name",
    [
        # CopySpell.retarget field, no ChangeTargets node (CR 707.10c copy).
        "Fork",
        "Twincast",
        # Counter tag — counter_control's lane.
        "Counterspell",
    ],
)
def test_spell_redirect_excludes(name):
    assert "spell_redirect" not in _keys(name)


def test_fork_keeps_its_copy_lane():
    assert ("spell_copy_makers", "you", "") in _idents("Fork")


# ── task B-5: combat_choice_makers — you make opponents' combat choices ──────
# Master Warcraft / Odric, Master Tactician / Melee / Brutal Hordechief /
# Berserker's Frenzy (15-20 arm): the card transfers the combat DECLARATION
# choices — normally the active player picks attackers (CR 508.1a) and the
# defending player picks blockers (CR 509.1a) — to YOU. A forced-combat deck's
# control instrument, distinct from goad (goad_makers — the creature must
# attack, its controller still chooses how) and forced attack/block without
# choice (Fumiko, War's Toll, Berserker's Frenzy's 1-14 ForceBlock arm).
#
# Phase has no typed choose-attackers/choose-blockers node — all 5 corpus
# members park the clause as Unimplemented residue, so the lane is bridge-
# only (ledgered upstream_parse_failure row, census 5/35397 records, zero
# false positives at v0.23.0). Master Warcraft emits ZERO signals today.


@pytest.mark.parametrize(
    "name",
    [
        "Master Warcraft",
        "Brutal Hordechief",
        "Odric, Master Tactician",
        "Melee",
        "Berserker's Frenzy",
    ],
)
def test_combat_choice_makers_fires(name):
    assert ("combat_choice_makers", "opponents", "") in _idents(name)


def test_combat_choice_hordechief_keeps_its_drain_lane():
    # The activated choice arm and the attack-drain trigger are separate
    # abilities — the new key must not displace the existing lanes.
    idents = _idents("Brutal Hordechief")
    assert ("combat_choice_makers", "opponents", "") in idents
    assert ("lifeloss_makers", "opponents", "") in idents


@pytest.mark.parametrize(
    "name",
    [
        # Forced attack (typed MustAttack static) — no choice transferred.
        "Fumiko the Lowblood",
        # GoadAll — goad_makers' lane (controller still picks blocks).
        "Disrupt Decorum",
        # CantBlock static — evasion, not choice.
        "Bedlam",
    ],
)
def test_combat_choice_makers_excludes(name):
    assert "combat_choice_makers" not in _keys(name)


# ── Verified-review F1: the keep_n_wrath bridge must respect the lane gates ──
# The bridge's match ("sacrifices/destroys the rest") fired on mass LAND
# denial whose choose step parses as residue — exactly the class
# _KEEP_N_CHOOSE_TYPES exists to exclude (Land absent: a land reset is
# denial, not a board reset a voltron deck wants). Limited Resources is
# purely lands; Balance's rest-clause hangs off its lands choose (the
# creature arm rides "the same way", which no bounded text read can honestly
# attribute) — both adjudicated excluded, conservatively for Balance.


@pytest.mark.parametrize("name", ["Balance", "Limited Resources"])
def test_keep_n_wrath_bridge_excludes_land_resets(name):
    assert "keep_n_wrath" not in _keys(name)


# ── Retirement canaries for card_classify's crosswalk reads ───────────────────


@pytest.mark.retirement_canary
@pytest.mark.parametrize("name", ["Ellie, Vengeful Hunter", "Atreus, Impulsive Son"])
def test_survivors_partner_is_still_generic_canary(name):
    """Retirement canary for ``crosswalk.core.PARTNER_GROUPS_PHASE_COLLAPSES``.
    Phase v0.94.0 parses partner—Survivors and partner—Father & son as
    ``Partner{Generic}`` (plain partner), which CR 702.124f keeps apart. When phase
    gives them their own variants, this fails RETIRE-READY."""
    rec = _record(name)
    kinds = [
        kw["Partner"]
        for kw in rec.get("keywords") or []
        if isinstance(kw, dict) and "Partner" in kw
    ]
    group = next(g for g in PARTNER_GROUPS_PHASE_COLLAPSES if g in rec["oracle_text"])
    assert kinds == [{"type": "Generic"}], (
        "crosswalk.core._corrected_partner_kind: RETIRE-READY — phase now reads "
        f"{name}'s partner—{group} ability as {kinds}. Map the new variant in "
        "card_classify._PARTNER_KIND_OF_VARIANT, then delete "
        "PARTNER_GROUPS_PHASE_COLLAPSES, _corrected_partner_kind and this canary."
    )


@pytest.mark.retirement_canary
def test_cryptic_spires_mana_is_still_a_residue_canary():
    """Retirement canary for ``crosswalk.reads.CIRCLED_COLORS_RESIDUE``. Phase
    v0.94.0 parks Cryptic Spires' mana ability as an ``Unimplemented`` residue, so
    its trees carry no ``Mana`` effect (and ``mana_colors`` reads the residue as
    ``"any"``)."""
    trees = trees_for(test_card("Cryptic Spires"))
    has_mana_node = any(
        tag_of(c.node) == "Mana"
        for tree in trees
        for u in tree.units
        for c in u.effects
    )
    still_residue = (
        any(CIRCLED_COLORS_RESIDUE in r for tree in trees for r in tree.residues())
        and not has_mana_node
    )
    assert still_residue, (
        "crosswalk.reads.mana_colors: RETIRE-READY — phase now parses Cryptic "
        "Spires' mana ability. Delete CIRCLED_COLORS_RESIDUE, its check in "
        "mana_colors and this canary."
    )


@pytest.mark.retirement_canary
def test_verdant_mastery_piles_are_still_lost_canary():
    """Retirement canary for ``crosswalk.reads.lost_pile_count``. Phase v0.94.0
    loses Verdant Mastery's piles ("Put two of them onto the battlefield tapped
    under your control and the rest into your hand"): no count on the battlefield
    moves, and the hand pile parsed as a ``ChangeZoneAll`` onto your battlefield.
    When phase counts the piles, the gate stops matching and this fails
    RETIRE-READY."""
    (tree,) = trees_for(test_card("Verdant Mastery"))
    piles = [lost_pile_count(u) for u in tree.units]
    assert 2 in piles, (
        "crosswalk.reads.lost_pile_count: RETIRE-READY — phase now parses Verdant "
        "Mastery's piles. Read your pile's count off the tree, then delete "
        "lost_pile_count, _YOUR_PILE_RE and this canary."
    )


@pytest.mark.parametrize("name", ["Earth Village Ruffians", "Wildgrove Summoner"])
def test_a_dies_trigger_returning_another_card_is_no_self_return(name):
    """``is_dies_return_trigger`` (undying / persist, CR 702.93a / 702.79a) wants the
    object that died. Earthbend's "when it dies, return it" watches the animated
    land; Wildgrove Summoner puts the Forests it seeks onto the battlefield."""
    from mtg_utils._card_ir.crosswalk import is_dies_return_trigger

    units = [u for t in trees_for(test_card(name)) for u in t.iter_units("trigger")]
    assert units
    assert not any(is_dies_return_trigger(u.node) for u in units)


@pytest.mark.retirement_canary
def test_glorfindel_blocking_limit_misparse_canary():
    """Phase v0.94.0 parses Glorfindel, Dauntless Rescuer's "can't be blocked by more
    than one creature each combat this turn" as ``CantBeBlockedBy`` a typeless
    filter, so ``reads.limits_blockers_to_one`` (cut-check's menace interaction)
    misses it. RETIRE-READY when the mode reads ``CantBeBlockedByMoreThan``: then
    cut-check flags menace + Glorfindel with no change, and this canary goes."""
    from mtg_utils._card_ir.crosswalk.reads import limits_blockers_to_one

    trees = trees_for(test_card("Glorfindel, Dauntless Rescuer"))
    assert not any(limits_blockers_to_one(t) for t in trees), (
        "Glorfindel: RETIRE-READY — phase now parses the blocking limit; delete "
        "this canary and its backlog line."
    )


@pytest.mark.retirement_canary
def test_wylls_reversal_target_constraint_canary():
    """Phase v0.94.0 drops Wyll's Reversal's "with one or more targets", leaving a
    bare ``StackSpell`` target. ``_analysis.multipliers._copy_reason`` works
    around it: a spell copy beside a ``ChangeTargets`` (a redirect) needs a spell
    with targets, which a creature commander's spell is not (CR 115.1a/b), so it
    copies the commander's targeted triggers at most. RETIRE-READY when the
    target carries the constraint: delete that ``ChangeTargets`` arm and this
    canary."""
    from mtg_utils._analysis.multipliers import commander_multipliers

    (rec,) = test_phase_records("Wyll's Reversal")
    head = rec["abilities"][0]["effect"]
    assert head["target"] == {"type": "StackSpell"}, (
        "Wyll's Reversal: RETIRE-READY — phase types its target constraint; "
        "delete multipliers' ChangeTargets arm and this canary."
    )
    # Krenko's tokens come off an activated ability: nothing it can copy.
    out = commander_multipliers(
        [test_card("Wyll's Reversal")], [test_card("Krenko, Mob Boss")]
    )
    assert "Wyll's Reversal" not in out


@pytest.mark.parametrize(
    "name", ["Earth Village Ruffians", "Fatal Fissure", "Bumi's Feast Lecture"]
)
def test_earthbend_is_dies_recursion(name):
    """CR 701.66a: earthbend's land returns "when that land dies or is put into
    exile" — dies-recursion set up on a land, like a granted undying. Bumi's Feast
    Lecture makes a Food first: its return names the land, not the token, since
    phase v0.148.0."""
    assert ("dies_recursion", "you", "") in _idents(name)


@pytest.mark.parametrize(
    ("name", "reaches_permanent"),
    [
        ("Lightning Bolt", True),  # "any target" (CR 115.4)
        ("Screaming Nemesis", True),  # "any other target": Typed, no controller
        ("Comet Storm", True),  # ParentTarget back to "Choose any target"
        ("Pestilence", True),  # each creature and each player
        ("Mogis, God of Slaughter", False),  # "that player": ScopedPlayer
        ("Guttersnipe", False),  # each opponent: DamageEachPlayer
        ("Aragorn, the Uniter", False),  # "target opponent": Typed, controller set
        ("Aggressive Sabotage", False),  # ParentTarget back to "Target player"
        ("Repercussion", False),  # "that creature's controller"
    ],
)
def test_effect_reaches_permanent_tells_a_permanent_from_a_player(
    name, reaches_permanent
):
    """``effect_reaches_permanent``: damage dealt to a player makes them lose life
    (CR 120.3a); only damage that can be dealt to a battle, creature or
    planeswalker (CR 120.1) reaches the board — ``effect_reaches_player``'s
    other side, over the one shared target read."""
    from mtg_utils._card_ir.crosswalk import (
        DAMAGE_EFFECT_TAGS,
        effect_reaches_permanent,
        iter_typed_nodes,
    )

    reads = [
        effect_reaches_permanent(n, u.node)
        for u in _tree(name).units
        for n in iter_typed_nodes(u.node)
        if tag_of(n) in DAMAGE_EFFECT_TAGS
    ]
    assert reads, name
    assert any(reads) is reaches_permanent


# Granted alternative costs, explore, attractions, time counters, cast-from-top
# power ceilings and modified permanents: the reads behind their serves.


@pytest.mark.parametrize(
    ("name", "face", "kind"),
    [
        ("Ninja Teen", None, "sneak"),
        ("Norman Osborn // Green Goblin", "Green Goblin", "mayhem"),
        ("Peter Parker // Amazing Spider-Man", "Amazing Spider-Man", "web-slinging"),
    ],
)
def test_a_granted_alt_cost_keyword_opens_alt_cost_keyword(name, face, kind):
    """A grant of sneak / mayhem / web-slinging (CR 702.190a / 702.187b /
    702.188a) is read off the granting node — an ``AddKeyword`` modification or
    a ``CastWithKeyword`` static — so the granter opens the lane the printed
    keyword opens."""
    from mtg_utils._card_ir.crosswalk import granted_alt_cost_kinds

    tree = _tree(name, face)
    assert any(kind in granted_alt_cost_kinds(u) for u in tree.units)
    assert "alt_cost_keyword" in _keys(name, face)


def test_lightfoot_rogue_sneak_attack_is_not_an_alt_cost():
    # "Sneak Attack —" is a flavor word (CR 207.2d: no rules meaning), not the
    # sneak keyword.
    assert "alt_cost_keyword" not in _keys("Lightfoot Rogue")


def test_a_granted_explore_is_an_explore_maker():
    # Glowcap Lantern's equipped creature has "Whenever this creature attacks,
    # it explores." (CR 701.44a): the Explore node sits in the GrantTrigger body.
    assert "explore_makers" in _keys("Glowcap Lantern")
    # The payoff watches the event; it never explores itself.
    assert "explore_makers" not in _keys("Wildgrowth Walker")
    assert "explore_matters" in _keys("Wildgrowth Walker")


@pytest.mark.parametrize("name", ["Step Right Up", "Line Cutter"])
def test_opening_and_visiting_attractions_are_attractions_matter(name):
    # CR 701.51b (open an Attraction) and 701.52a (roll to visit) are typed
    # effect nodes; the word row reads only the reminder-stripped oracle.
    assert "attractions_matter" in _keys(name)


def test_a_time_counter_reference_is_suspend_matters():
    """Clockspinning's "target permanent or suspended card" carries a
    time-counter predicate (CR 702.62b), with no time-counter placement."""
    from mtg_utils._card_ir.crosswalk import time_counter_kind_refs

    assert any(time_counter_kind_refs(u.node) for u in _tree("Clockspinning").units)
    assert "suspend_matters" in _keys("Clockspinning")
    # A counter manipulator that never names time counters stays out.
    assert "suspend_matters" not in _keys("Power Conduit")


def test_a_cast_from_the_top_power_ceiling_is_low_power_matters():
    # "cast a creature spell with power 2 or less from the top of your
    # library": the permission's filter names cards in your library.
    assert "low_power_matters" in _keys("Assemble the Players")
    assert "low_power_matters" not in _keys("Vizier of the Menagerie")


@pytest.mark.parametrize(
    "name",
    [
        "Kami's Flare",  # "if you control a modified creature" (a quantity check)
        "Upriser Renegade",  # "for each other modified creature you control"
        "Walking Skyscraper",  # a cost reduction's count
        "Skyward Spider",  # "as long as it's modified" (its own condition)
        "War Machine, Avenging Arsenal",  # a granted static's affected set
        "Iron Man, Armored Avenger",  # "other attacking modified creatures"
        "Chishiro, the Shattered Blade",  # a subject filter
    ],
)
def test_modified_payoffs_are_modified_matters(name):
    """CR 700.9: a permanent is modified if it has a counter, is equipped, or is
    enchanted by an Aura its controller controls. phase types it as one
    ``Modified`` predicate, read wherever the card names modified creatures of
    yours."""
    from mtg_utils._card_ir.crosswalk import references_modified

    assert any(references_modified(u) for u in _tree(name).units)
    assert "modified_matters" in _keys(name)


def test_a_counter_hoser_is_not_modified_matters():
    assert "modified_matters" not in _keys("Blightbeetle")


def _trigger_events(name: str) -> set[str]:
    return {u.trigger_event for u in _tree(name).units if u.origin == "trigger"}


@pytest.mark.parametrize(
    "name",
    [
        "The Gitrog Monster",  # "land cards … into your graveyard from anywhere"
        "Emrakul, the Aeons Torn",  # "~ is put into a graveyard from anywhere"
        # "from anywhere other than the battlefield": the clause's origin.
        "Disa the Restless",
    ],
)
def test_graveyard_arrival_with_no_origin_is_not_a_death(name):
    """Phase leaves ``origin`` unset for "put into a graveyard from anywhere"; a
    watched CARD (an owner, no controller — CR 108.4) can arrive from any zone, so
    the event is a zone change, never a death (CR 603.6c, 700.4)."""
    events = _trigger_events(name)
    assert "changes_zone" in events
    assert "dies" not in events


@pytest.mark.parametrize(
    "name",
    [
        "Aetherworks Marvel",  # "a permanent you control is put into a graveyard"
        # "a permanent is put into an opponent's graveyard": phase v0.131.0
        # writes the battlefield origin (CR 110.1: a permanent is on it).
        "Patron of the Nezumi",
        "Genju of the Cedars",  # "enchanted Forest is put into a graveyard"
        "Tezzeret's Touch",  # "enchanted artifact is put into a graveyard"
        "Silent-Chant Zubera",  # origin Battlefield: a plain "dies"
    ],
)
def test_permanent_put_into_a_graveyard_is_a_death(name):
    """A watched PERMANENT (a controller, or the object an Aura is attached to) is
    on the battlefield (CR 110.1), so its arrival in a graveyard is a death."""
    assert "dies" in _trigger_events(name)


def test_land_sacrifice_matters_keeps_the_from_anywhere_watchers():
    assert ("land_sacrifice_matters", "you", "") in _idents("Titania, Voice of Gaea")


def test_kill_engine_payoff_includes_an_opponent_graveyard_arrival():
    # "Whenever a creature card is put into an opponent's graveyard from
    # anywhere, you gain 1 life" (Profane Memento) fires on every kill.
    assert ("kill_engine", "you", "payoff") in _idents("Profane Memento")


# ── The backlog reads block (2026-11-27) ────────────────────────────────────────


def test_an_aura_trigger_s_it_is_the_enchanted_creature():
    """ "Whenever enchanted creature becomes blocked, it gets +4/+0 and gains
    trample" (Bestial Fury): phase leaves the "it" a ``ParentTarget`` with no
    target, which it binds to the trigger event's object, the enchanted
    creature (``crosswalk.boosts.trigger_referent``)."""
    assert ("aura_equip_kw_grant", "you", "trample") in _idents("Bestial Fury")
    # "the other creature gains first strike": the creature in combat with it
    assert not any(
        k == "aura_equip_kw_grant" for k, _s, _t in _idents("Mammoth Harness")
    )


def test_a_gathered_exile_of_another_players_cards_is_theft():
    """ "target opponent exiles the top card of their library, a card at random
    from their graveyard, and a card at random from their hand. You may cast a
    spell from among cards exiled this way" (Crabomination): a ``ChooseFromZone``
    gather over the targeted player's zones, then one ``ChangeZoneAll`` of the
    gathered set."""
    idents = _idents("Crabomination")
    assert ("theft_makers", "opponents", "") in idents
    assert ("opp_top_exile", "you", "") in idents


def test_a_perpetual_shrink_is_a_shrink_node_for_the_ledger_gate():
    from mtg_utils._analysis.bridge_ledger import _no_shrink_node
    from mtg_utils._card_ir.trees import trees_for
    from mtg_utils.testkit import test_card, test_signals

    test_signals("Davriel's Withering")
    assert not any(
        _no_shrink_node(t) for t in trees_for(test_card("Davriel's Withering"))
    )


# ── Phase's own shapes for four retired ledger rows (vetting-2026-11-27) ───────


@pytest.mark.parametrize("name", ["Duneblast", "Mount Doom"])
def test_a_tracked_set_keep_is_a_keep_n_wrath(name):
    """ "Choose up to one creature. Destroy the rest." (Duneblast): phase's
    ``ChooseObjectsIntoTrackedSet`` then a ``DestroyAll`` sparing the set."""
    from mtg_utils._analysis.bridge_ledger import keep_n_shape_b_reads

    assert [s for s, _raw in keep_n_shape_b_reads(_tree(name))] == ["each"]
    assert ("keep_n_wrath", "each", "") in _idents(name)


def test_granted_casualty_is_a_sacrifice_outlet():
    # "Each instant and sorcery spell you cast has casualty 1": a
    # ``CastWithKeyword{Casualty 1}`` static (CR 702.153a: you sacrifice as you
    # cast), read by the links as a sacrifice the card hands out
    from mtg_utils._analysis.lanes.board_and_ramp import _sacrifice_outlets

    for name in ("Anhelo, the Painter", "Silverquill, the Disputant"):
        assert _sacrifice_outlets(_tree(name))


@pytest.mark.parametrize(
    ("name", "keyword"), [("Solid Footing", "Vigilance"), ("Ram Through", "Trample")]
)
def test_a_typed_keyword_payoff_is_a_keyword_tribe(name, keyword):
    """Solid Footing's static on ``EnchantedBy + WithKeyword Vigilance``; Ram
    Through's ``DealDamage.excess.source_keyword: Trample``."""
    from mtg_utils._analysis.tree_synthesis.types_tribal import (
        structural_keyword_subjects,
    )

    assert keyword in structural_keyword_subjects(_tree(name))
