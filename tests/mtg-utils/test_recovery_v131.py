"""Real-card pins for the recovered readings the phase v0.131.0 pin bump taught:
clauses phase now fails closed on and parks as residues (``unparsed_verb_arguments``
and kin) that it typed at v0.118.0. Each recovered reading only runs on an
``Unimplemented`` node, so a phase fix retires it by itself; the clauses no
recovered reading can carry are bridge-ledger rows, retired by
``test_bridge_ledger``'s gap check."""

from __future__ import annotations

import pytest

from mtg_utils.testkit import test_signals


def _idents(name: str) -> set[tuple[str, str, str]]:
    return {(s.key, s.scope, s.subject) for s in test_signals(name)}


# ── A parked sweep (``recovery.EACH_PERMANENT``; ``removal_tutors.recovered_sweep``)


@pytest.mark.parametrize(
    "name",
    [
        "Harsh Mercy",  # "Destroy all creatures that aren't of a type chosen …"
        "Celestial Judgment",  # "Destroy each creature not chosen this way"
        "Tropical Storm",  # "deal X damage to each creature with flying and …"
        "Disorder",  # "deal 2 damage to each white creature and each player …"
    ],
)
def test_a_parked_destroy_or_burn_sweep_is_mass_removal(name):
    idents = _idents(name)
    assert ("mass_removal", "you", "") in idents
    # its creatures die (CR 700.4): the sweep half of a mass-death turn
    assert ("mass_removal", "you", "creature") in idents


def test_a_parked_exile_sweep_is_mass_removal_without_deaths():
    # "exile each creature not chosen by any player this way": exiled, not dead
    idents = _idents("Sculpted Sunburst")
    assert ("mass_removal", "you", "") in idents
    assert ("mass_removal", "you", "creature") not in idents


@pytest.mark.parametrize(
    "name",
    [
        # "deal damage to each opponent equal to the number of tapped creatures
        # that opponent controls": each player, not each creature
        "Mjölnir, Storm Hammer",
        # "it deals 2 damage to each creature blocking it": one combat's
        # creatures, not the board
        "Trailblazer's Torch",
    ],
)
def test_a_parked_burn_over_players_or_one_combat_is_no_sweep(name):
    assert not any(k == "mass_removal" for k, _s, _t in _idents(name))


def test_a_parked_mass_bounce_is_mass_bounce_and_tempo():
    # "Return all nonland permanents not chosen this way to their owners' hands"
    idents = _idents("Consuming Tide")
    assert ("mass_bounce", "any", "") in idents
    assert ("bounce_tempo", "you", "") in idents


# ── A parked burn to a player other than you is life loss (CR 120.3a) ───────────


@pytest.mark.parametrize(
    "name",
    [
        "Chandra's Flame Wave",  # "to target player and each creature …"
        "Flame Wave",  # "to target player or planeswalker and each creature …"
        "Incite Rebellion",  # "to that player and each creature that player …"
    ],
)
def test_a_parked_burn_to_another_player_drains(name):
    assert ("lifeloss_makers", "opponents", "") in _idents(name)


HALLOWS_EVE = "All Hallow's Eve"


# invariant: it read so already, and no test held it
def test_a_card_that_puts_itself_away_is_recast_once():
    """All Hallow's Eve waits in exile with its counters, then puts itself into the
    graveyard: it happens once, and is no engine that casts permanents again."""
    idents = _idents(HALLOWS_EVE)
    assert ("permanent_recast", "you", "reanimate") in idents
    assert ("permanent_recast", "you", "") not in idents


# ── A parked reanimation you perform is yours (CR 110.2a) ───────────────────────


@pytest.mark.parametrize("name", ["Necromantic Selection", "Zero Point Ballad"])
def test_a_parked_reanimation_you_perform_is_recursion(name):
    # "return a creature card put into a graveyard this way to the battlefield
    # under your control"
    idents = _idents(name)
    assert ("creature_recursion", "you", "battlefield") in idents
    assert ("permanent_recast", "you", "reanimate") in idents


def test_a_parked_each_player_mass_reanimation_is_recursion_en_masse():
    # "return all creature cards of a type chosen this way from their graveyard
    # to the battlefield": each player's own, every one of them
    idents = _idents("Patriarch's Bidding")
    assert ("creature_recursion", "you", "battlefield") in idents
    assert ("creature_recursion", "you", "mass") in idents


def test_a_parked_reanimation_from_an_opponents_graveyard():
    # "for each opponent, put a creature card from that player's graveyard … onto
    # the battlefield under your control": a creature that reanimates
    # (reanimator), but out of an opponent's graveyard only — the recursion
    # lanes' graveyard-hate gate (crosswalk.graveyard_recursion's Opponent veto)
    idents = _idents("The Weaver King")
    assert ("reanimator", "you", "") in idents
    assert not any(k == "creature_recursion" for k, _s, _t in idents)


def test_a_parked_exile_is_a_cast_permissions_exile_source():
    # "exile all cards from that player's hand, then they draw that many cards.
    # You may play lands and cast spells from among the exiled cards …"
    assert ("cast_from_exile", "you", "") in _idents("Elder Brain")


# ── A parked counter removal (token ``remove_counter``) ─────────────────────────


def test_a_parked_counter_removal_from_exiled_cards_is_exile_matters():
    # "Then remove a time counter from each other card you own in exile"
    idents = _idents("Alaundo the Seer")
    assert ("exile_matters", "you", "") in idents
    # a removal of one niche kind is no kindless counter doer
    assert not any(k == "any_counter_makers" for k, _s, _t in idents)


# ── A prevention parked with a listed rider (``prevention_listed_rider``) ───────


@pytest.mark.parametrize("name", ["Bloatfly Swarm", "Sekki, Seasons' Guide"])
def test_a_prevention_with_a_listed_rider_is_damage_prevention(name):
    idents = _idents(name)
    assert ("damage_prevention", "you", "") in idents
    # "If damage would be dealt to ~": a shield of the card alone
    assert not any(k == "board_protection" for k, _s, _t in idents)


def test_a_parked_preventions_later_instruction_recovers_its_own_verb():
    # Sekki's "… and create that many 1/1 colorless Spirit creature tokens" is a
    # token the card makes, not part of the prevention's reading
    assert ("permanent_etb", "you", "put") in _idents("Sekki, Seasons' Guide")


# ── The seam's patterns, on lines no card parks today ───────────────────────────


@pytest.mark.parametrize(
    ("before", "who"),
    [
        ("Target player reveals their hand and discards", "target player"),
        ("When ~ enters, target player discards", "target player"),
        # synthetic: a second subject between the player and the verb
        ("Each opponent loses 1 life and you gain 1 life and draw", None),
        ("Target opponent reveals their hand, then discards", None),
    ],
)
def test_peeled_subject_reads_one_and_joined_verb(before, who):
    from mtg_utils._card_ir.recovery import _PEELED_SUBJECT_RX

    found = _PEELED_SUBJECT_RX.search(before)
    assert (found.group(1).lower() if found else None) == who


@pytest.mark.parametrize(
    ("clause", "board"),
    [
        ("destroy all creatures that aren't of a type chosen this way", True),
        ("destroy all artifacts and enchantments", True),
        ("exile each creature not chosen this way", True),
        # synthetic: cards in a zone, and one combat's creatures
        ("exile all artifact and enchantment cards from all graveyards", False),
        ("exile all artifact creature cards from all graveyards", False),
        ("destroy each creature blocking it", False),
    ],
)
def test_each_permanent_object_is_a_board_not_cards_in_a_zone(clause, board):
    import re

    from mtg_utils._card_ir.recovery import _EACH_PERMANENT_OBJECT

    head = r"\b(?:destroy|exile)\s+"
    assert (
        bool(re.search(head + _EACH_PERMANENT_OBJECT, clause, re.IGNORECASE)) is board
    )


# (Impatience is read whole by our parser since 2026-12-24, and as phase's own typed
# cards read there: Copper Tablet, Razor Pendulum)
# invariant: what a parked burn reads
@pytest.mark.parametrize("name", ["Antagonism"])
def test_a_parked_burn_on_each_players_step_hits_you_too(name):
    """ "At the beginning of each player's end step, ~ deals 2 damage to that
    player unless …": the step's player, you included — ``each``, never the
    opponents alone."""
    idents = _idents(name)
    assert ("lifeloss_makers", "each", "") in idents
    assert ("lifeloss_makers", "opponents", "") not in idents


# ── A basic land type names a land (CR 205.3i) ──────────────────────────────────


def test_a_parked_destroy_of_all_plains_is_land_destruction():
    """Raiding Party: "Then destroy all Plains that weren't chosen this way by
    any player" — parked, read as a sweep over lands (two ledger rows before)."""
    idents = _idents("Raiding Party")
    assert ("land_destruction", "you", "destroy") in idents
    assert ("mass_land_denial", "each", "destroy") in idents


def test_a_parked_sacrifice_of_forests_sacrifices_lands():
    # Wood Elemental: "As this creature enters, sacrifice any number of
    # untapped Forests."
    assert ("land_sacrifice_makers", "you", "") in _idents("Wood Elemental")


# ── A player's board named beside the player is a sweep ─────────────────────────


@pytest.mark.parametrize(
    "name",
    [
        # "deals 2 damage to target player and each creature that player controls"
        "Chandra's Flame Wave",
        # "to that player and each creature that player controls" (two ledger
        # rows before the seam marked the board)
        "Mob Verdict",
        "Incite Rebellion",
        # "to target player or planeswalker and each creature that player or
        # that planeswalker's controller controls"
        "Flame Wave",
    ],
)
def test_a_parked_burn_over_a_players_board_is_a_sweep(name):
    assert ("mass_removal", "you", "") in _idents(name)


def test_an_ultimates_sweep_is_out_of_reach():
    # Chandra, Flame's Fury's -8 is the same clause on a planeswalker's
    # ultimate, which mass_removal leaves out (a ledger row served it before).
    assert "mass_removal" not in {i[0] for i in _idents("Chandra, Flame's Fury")}


def test_a_parked_discard_after_anothers_revealed_hand_is_theirs():
    """Persecute: "Target player reveals their hand and discards all cards of
    that color" — a typed reveal plus a parked, subject-less "discard …"; the
    seam reads the revealing player as its actor, so it is no discard outlet
    of yours. (Shatter Assumptions, this test's card until phase v0.133.0,
    types its discards now, on the revealing player.)"""
    from mtg_utils._card_ir.recovery import OTHER_PLAYER
    from mtg_utils._card_ir.trees import trees_for
    from mtg_utils.testkit import test_card

    discards = [
        c
        for tree in trees_for(test_card("Persecute"))
        for unit in tree.units
        for c in unit.effects
        if c.recovered_by == "discard"
    ]
    assert discards
    assert all(OTHER_PLAYER in c.reading for c in discards)
    for name in ("Persecute", "Shatter Assumptions"):
        assert "discard_outlet" not in {i[0] for i in _idents(name)}


@pytest.mark.parametrize(
    ("clause", "land"),
    [
        ("destroy all Plains that weren't chosen this way", True),
        ("sacrifice any number of untapped Forests", True),
        # a count beside the object names no land (Quarry Colossus)
        ("put it beneath the top X, where X is the number of Plains", False),
        ("destroy target non-Island land", False),
    ],
)
def test_a_land_type_names_a_land_only_as_the_object(clause, land):
    from mtg_utils._card_ir.recovery import _names_a_land_type

    assert _names_a_land_type(clause) is land


def test_a_permission_another_player_gets_is_no_enters_payload():
    # Lightstall Inquisitor: "each opponent exiles a card from their hand and
    # may play that card for as long as it remains exiled" — theirs, not yours.
    assert "self_etb_payload" not in {i[0] for i in _idents("Lightstall Inquisitor")}


# ── A population phase types as one object (``recovery.mark_populations``) ──


def _marked(name: str, tag: str) -> list[bool]:
    from mtg_utils._card_ir.crosswalk import tag_of
    from mtg_utils._card_ir.trees import trees_for
    from mtg_utils.testkit import test_card

    return [
        c.population
        for t in trees_for(test_card(name))
        for u in t.units
        for c in u.effects
        if tag_of(c.node) == tag
    ]


def _raw_effects(name: str, tag: str) -> list[dict]:
    from mtg_utils.testkit import test_phase_records

    out = []

    def walk(o):
        if isinstance(o, dict):
            if o.get("type") == tag:
                out.append(o)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    for rec in test_phase_records(name):
        walk(rec)
    return out


# invariant: phase says it since v0.155.0, and the base has that pin
@pytest.mark.parametrize(
    ("name", "tag"),
    [
        # "Regenerate each creature you control"
        ("Wrap in Vigor", "Regenerate"),
        # "All permanents you control phase out"
        ("Teferi's Protection", "PhaseOut"),
    ],
)
def test_phase_scopes_a_mass_effect_to_all(name, tag):
    """``scope: All`` since v0.155.0, where the effect was typed as a targeted one."""
    assert [(e.get("scope") or {}).get("type") for e in _raw_effects(name, tag)] == [
        "All"
    ]
    assert ("own_target_spell", "you", "") not in _idents(name)


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "tag"),
    [
        # "Put a counter of that kind on each other creature you control"
        ("Contractual Safeguard", "PutChosenCounter"),
    ],
)
def test_population_mark_canary(name, tag):
    """Phase types these mass effects exactly as their targeted forms: one
    effect on a ``Typed`` filter, no ``*All`` variant, no ``All`` scope. The
    recovery stage marks the population (``ConceptNode.population``, read by
    ``crosswalk.acts_on_a_group``) from the text. Fails once phase gives the
    effect a mass form or a scope of its own: then read that and drop the
    mark's case."""
    raw = _raw_effects(name, tag)
    assert raw, f"population mark: RETIRE-READY — phase no longer types {name}'s {tag}"
    assert all(
        (e.get("target") or {}).get("type") == "Typed"
        and ((e.get("scope") or {}).get("type") != "All")
        for e in raw
    ), f"population mark: RETIRE-READY — phase scopes {name}'s {tag}; drop the mark"
    assert True in _marked(name, tag)
    assert ("own_target_spell", "you", "") not in _idents(name)


@pytest.mark.parametrize("name", ["Mending Touch", "Haystack"])
def test_a_targeted_peer_is_no_population(name):
    """ "Regenerate target creature", "Target creature you control phases out"."""
    tag = "Regenerate" if name == "Mending Touch" else "PhaseOut"
    assert True not in _marked(name, tag)


@pytest.mark.parametrize(
    ("text", "tags"),
    [
        ("Regenerate each creature you control.", {"Regenerate"}),
        ("All permanents you control phase out.", {"PhaseOut"}),
        ("Regenerate target creature.", set()),
        ("Target creature you control phases out.", set()),
        # "each" opens no subject of "phases out": the upkeep's
        ("At the beginning of each upkeep, enchanted creature phases out.", set()),
        # players, not objects
        ("Each opponent loses 2 life and creatures they control phase out.", set()),
        ("Regenerate each player.", set()),
        # a quoted ability is the granted object's own
        (
            (
                'Enchanted creature has "At the beginning of your upkeep, all '
                'creatures you control phase out."'
            ),
            set(),
        ),
        (
            (
                "All permanents other than Disciple of Caelus Nin and the chosen "
                "permanents phase out."
            ),
            {"PhaseOut"},
        ),
        (
            (
                "You gain protection from everything, and all permanents you "
                "control phase out."
            ),
            {"PhaseOut"},
        ),
    ],
)
def test_population_effects_grammar(text, tags):
    from mtg_utils._card_ir.clause_grammar import population_effects

    assert population_effects(text) == tags


# ── The backlog reads block (2026-11-27) ────────────────────────────────────────


def _concepts(name: str) -> list[str]:
    from mtg_utils._card_ir.trees import trees_for
    from mtg_utils.testkit import test_card

    test_signals(name)  # seeds the card's trees
    return [
        c.concept
        for t in trees_for(test_card(name))
        for u in t.units
        for c in u.effects
    ]


def test_a_serial_list_of_instructions_is_split():
    """ "If you can't, sacrifice it, put a +1/+1 counter on enchanted creature,
    and that creature gains flying" (Cocoon): the bare comma before "put" breaks
    the list too, so the counter on the enchanted creature is read."""
    assert _concepts("Cocoon").count("place_counter") == 2
    assert ("boosts_others", "you", "counters") in _idents("Cocoon")
    # "choose that player or a permanent they control, copy that spell, and …"
    assert ("spell_copy_makers", "you", "") in _idents("Zevlor, Elturel Exile")


@pytest.mark.parametrize(
    ("text", "parts"),
    [
        (
            (
                "If you can't, sacrifice it, put a +1/+1 counter on enchanted "
                "creature, and that creature gains flying"
            ),
            [
                "put a +1/+1 counter on enchanted creature, and that creature gains flying"
            ],
        ),
        # no closing ", and" / ", then": no list
        ("If you do, sacrifice it, put a +1/+1 counter on it", []),
        # each item names its own player: left as it was
        (
            "discard a card, they lose 2 life, you draw a card, then you sacrifice ~",
            ["sacrifice ~"],
        ),
    ],
)
def test_serial_comma_grammar(text, parts):
    from mtg_utils._card_ir.recovery import ALLOWLIST, _later_clauses

    assert [p for _s, p in _later_clauses(text, ALLOWLIST)] == parts


@pytest.mark.retirement_canary
def test_parked_seek_canary():
    """ "Seek three nonland cards, then …" (Discover the Formula) parks as an
    ``unparsed_verb_arguments`` residue; the recovery stage's ``seek`` token
    reads it as phase's ``Seek`` concept (seek is the digital supplement's DD3:
    a card at random from your library). Fails once phase types the seek."""
    assert not _raw_effects("Discover the Formula", "Seek"), (
        "recovery seek token: RETIRE-READY — phase types Discover the Formula's "
        "seek; drop this case, and the token once no residue holds a seek"
    )
    assert "seek" in _concepts("Discover the Formula")
    assert ("seek_matters", "you", "") in _idents("Discover the Formula")


def test_another_players_seek_is_not_yours():
    # "exile target creature. Its controller seeks a creature card."
    assert "seek_matters" not in {k for k, _s, _t in _idents("Obscura Polymorphist")}


@pytest.mark.parametrize("name", ["Commander Liara Portyr", "Shellfish Scholar"])
def test_a_class_cost_reduction_is_no_cast_permission(name):
    """ "spells you cast from exile this turn cost {X} less to cast" is a cost
    reduction (CR 601.2f), never a permission to cast from that zone."""
    assert "cast_from_zone" not in _concepts(name)
    assert ("cost_reduction", "you", "") in _idents(name)


@pytest.mark.parametrize(
    ("text", "reduces"),
    [
        ("Spells you cast from your graveyard this turn cost {2} less to cast", True),
        (
            "spells you cast from exile this turn cost {X} less to cast, where X is 2",
            True,
        ),
        ("You may cast spells from your graveyard this turn", False),
        ("Instant spells you cast cost {1}{U} more to cast", False),
    ],
)
def test_class_cost_reduction_grammar(text, reduces):
    from mtg_utils._card_ir.clause_grammar import class_cost_reduction

    assert class_cost_reduction(text) is reduces


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    "name",
    [
        # "Target artifact creature's controller sacrifices it."
        "Arcum Dagsson",
        # "… Sacrifice it at the beginning of the next end step."
        "Slave of Bolas",
        # "When that creature leaves the battlefield this turn, sacrifice
        # this creature."
        "Heart Wolf",
    ],
)
def test_sacrificed_it_mark_canary(name):
    """Phase types "its controller sacrifices it", "sacrifice it" and a
    "sacrifice this creature" it binds to the ability's target as one node, a
    ``Sacrifice`` of ``ParentTarget`` with nobody named. The recovery stage
    marks which the text says (``ConceptNode.sacrificed_it``, read by the
    links). Fails once phase names who sacrifices, or binds the card: then
    read that and drop the mark's case."""
    raw = _raw_effects(name, "Sacrifice")
    assert raw, f"sacrificed-it mark: RETIRE-READY — {name} has no Sacrifice effect"
    assert all(
        (e.get("target") or {}).get("type") == "ParentTarget"
        and set(e) <= {"type", "target", "count"}
        for e in raw
    ), f"sacrificed-it mark: RETIRE-READY — phase types {name}'s sacrifice anew"


# ── The recovery stage's mark of a limit the text states and no node carries ──


def _unread(name: str) -> set[str]:
    from mtg_utils._card_ir.trees import trees_for
    from mtg_utils.testkit import test_card

    return {
        word
        for tree in trees_for(test_card(name))
        for unit in tree.units
        for c in unit.effects
        for word in c.unread
    }


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.parametrize(
    ("name", "word"),
    [
        # "Choose target opponent who has at least two fewer creature cards …"
        ("Keeper of the Dead", "a condition"),
        # "Destroy target creature if it shares a color with the most common …"
        ("Tsabo's Assassin", "a condition"),
        # "destroy each creature that blocked or was blocked this turn"
        ("Heat Stroke", "a combat state"),
        # "target permanent of the chosen color"
        ("Pentarch Paladin", "a chosen quality"),
        # "If the number is odd, … red creatures get +1/+1 …"
        ("Chaos Moon", "a condition"),
        # parked: "Activate no more times each turn than the number of snow
        # Swamps you control"
        ("Withering Wisps", "a limit"),
        # an Unimplemented head chose the creatures the mass verb destroys
        ("Do or Die", "a narrowing"),
        # "would die this turn, exile that creature instead", typed as an exile
        ("Runesword", "a replacement"),
        # "… and doesn't untap during your next untap step"
        ("Reveka, Wizard Savant", "a limit"),
        # "When its power becomes 20 this way, it deals 20 damage …"
        ("Inferno of the Star Mounts", "a condition"),
        # "for each creature that dealt damage to ~ this turn, destroy …"
        ("Giant Albatross", "a combat relation"),
    ],
)
def test_a_stated_limit_no_node_carries_is_marked(name, word):
    """``recovery.mark_unread``: the ability's own text states a limit
    (``clause_grammar.stated_limits``) that no node of its typed ability
    carries; the links count such an ability once."""
    assert word in _unread(name)


@pytest.mark.parametrize(
    "name",
    [
        # the condition governs the draw, not the destroy
        "Chain Assassination",
        # "If you search your library this way, shuffle"
        "Liliana's Scorn",
        # a replacement's "If … would die, exile … instead" (CR 614.1a)
        "Draugr Necromancer",
        # a duration: "for as long as it has a shield counter on it"
        "Shield Broker",
        # typed: "Activate only during your turn, before attackers are declared"
        "King's Assassin",
        # typed: "Destroy target creature if it has mana value 2 or less"
        "Fatal Push",
        # typed: "target attacking or blocking creature"
        "Kjeldoran Javelineer",
        # "It deals 5 damage instead if that target is white and/or blue": the
        # condition picks the form, the base damage happens either way
        "Lithomantic Barrage",
    ],
)
def test_a_limit_the_structure_carries_or_no_removal_has_is_not_marked(name):
    """Where the typed ability carries the limit, or the sentence that states
    it governs no removal instruction, nothing is marked."""
    assert not _unread(name)


@pytest.mark.parametrize(
    ("text", "kinds"),
    [
        (
            "Destroy target creature. If another creature died this turn, draw a card.",
            {},
        ),
        (
            "If that card has the chosen name, ~ deals 2 damage to any target.",
            {"condition": {"damage"}},
        ),
        (
            (
                "Whenever ~ attacks, destroy target permanent unless its controller "
                "has ~ deal damage to them equal to his power."
            ),
            {"condition": {"destroy"}},
        ),
        (
            (
                "If a nontoken creature an opponent controls would die, exile that "
                "card with an ice counter on it instead."
            ),
            {},
        ),
        ("CR 702.35a: If you discard this card, exile it instead.", {}),
        (
            "{T}: ~ deals 1 damage to target creature it's blocking.",
            {"combat relation": {"damage"}},
        ),
    ],
)
def test_stated_limits_grammar(text, kinds):
    from mtg_utils._card_ir.clause_grammar import stated_limits

    assert {k: set(v) for k, v in stated_limits(text).items()} == kinds


def _wrapper_of(rec: dict, tag: str) -> list[dict]:
    """Every ability wrapper (a dict with an ``effect``) whose effect is ``tag``."""
    out = []

    def walk(o):
        if isinstance(o, dict):
            if (o.get("effect") or {}).get("type") == tag:
                out.append(o)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(rec)
    return out


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "tag"),
    [
        ("Tsabo's Assassin", "Destroy"),
    ],
)
def test_dropped_condition_canary(name, tag):
    """phase types these conditional instructions with no condition on their
    wrapper (and none on the ability), so ``recovery.mark_unread`` marks them
    from the text. Fails once phase types the condition: then the mark falls
    away by itself (the structure carries it) — check the card reads and drop
    the row."""
    from mtg_utils.testkit import test_phase_records

    wrappers = [w for rec in test_phase_records(name) for w in _wrapper_of(rec, tag)]
    assert wrappers
    assert not any(w.get("condition") for w in wrappers), (
        f"unread condition mark: RETIRE-READY — phase types {name}'s condition"
    )


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "tag"),
    [
        # "each creature that blocked or was blocked this turn"
        ("Heat Stroke", "DestroyAll"),
        # "target permanent of the chosen color"
        ("Pentarch Paladin", "Destroy"),
    ],
)
def test_dropped_narrowing_canary(name, tag):
    """phase types these instructions' targets with no property for what the
    text narrows them to; ``recovery.mark_unread`` marks it. Fails once phase
    types a property there."""
    from mtg_utils.testkit import test_phase_records

    effects = [
        w["effect"] for rec in test_phase_records(name) for w in _wrapper_of(rec, tag)
    ]
    assert effects
    assert not any((e.get("target") or {}).get("properties") for e in effects), (
        f"unread narrowing mark: RETIRE-READY — phase narrows {name}'s target"
    )


@pytest.mark.retirement_canary
def test_replacement_typed_as_an_exile_canary():
    """Runesword's "If a creature dealt damage by the targeted creature would
    die this turn, exile that creature instead": phase types an exile of the
    targeted creature with no replacement node; the mark drops it. Fails once
    phase types the replacement."""
    raw = _raw_effects("Runesword", "ChangeZone")
    assert any(e.get("destination") == "Exile" and not e.get("origin") for e in raw), (
        "replacement mark: RETIRE-READY — phase no longer types Runesword's exile"
    )
    assert not _raw_effects("Runesword", "AddTargetReplacement"), (
        "replacement mark: RETIRE-READY — phase types Runesword's replacement"
    )


@pytest.mark.parametrize(
    ("name", "first"),
    [
        # "If that player can't, … then sacrifice Doom Foretold": the player's
        # sacrifice before the fallback carries no mark
        ("Doom Foretold", "Sacrifice"),
        # the transform condition is the exile's, not the ping's
        ("Chandra, Fire of Kaladesh // Chandra, Roaring Flame", "DealDamage"),
    ],
)
def test_a_fallbacks_mark_lands_on_its_own_sentence(name, first):
    """``recovery.mark_unread`` lays the instructions over the sentences in
    order: a condition marks only the instructions of its own sentence."""
    from mtg_utils._card_ir.crosswalk.reads import tag_of
    from mtg_utils._card_ir.trees import trees_for
    from mtg_utils.testkit import test_card

    firsts = [
        c
        for tree in trees_for(test_card(name))
        for unit in tree.units
        for c in unit.effects
        if tag_of(c.node) == first
        and tag_of(getattr(c.node, "target", None)) != "SelfRef"
    ]
    assert firsts
    assert not any(c.unread for c in firsts)


@pytest.mark.retirement_canary
def test_dropped_controller_canary():
    """Obelisk of Undoing's "target permanent you both own and control":
    phase types the target with no controller, so ``recovery.mark_unread``
    reads it as yours. Fails once phase names the controller."""
    from mtg_utils.testkit import test_phase_records

    (rec,) = test_phase_records("Obelisk of Undoing")
    (bounce,) = _raw_effects("Obelisk of Undoing", "Bounce")
    assert rec
    assert bounce["target"].get("controller") is None, (
        "yours mark: RETIRE-READY — phase types Obelisk of Undoing's controller"
    )
