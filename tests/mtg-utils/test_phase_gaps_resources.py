"""Phase gaps behind the counter / token / discard / energy / foretell / Food /
Treasure lanes (the resources slice of the phase-gap pass).

phase v0.104.0 parks each clause below as an ``Unimplemented`` residue, or drops
it outright. Each is filled one way, and each way retires itself:

* **Recovery** (ADR-0038) — the residue is re-decorated through an allowlisted
  grammar token, and the shared reads (``keyword_action_events``,
  ``keyword_counter_placements``, ``keyword_resource_events``) read the token
  (``recovered_by``): connive, amass and investigate off a ``where_x_binding``
  residue's sentence (the verb its X belongs to), devour, gaining and
  paying {E}, and foretell.
* **A lane arm over a recovered reading** — Jetmir's Fixer's Treasure-spent
  condition (``treasure_matters``).
* **A lane arm over a keyword parameter** — Tomik, Wielder of Law's affinity for
  planeswalkers (``ConceptTree.card_keyword_types``; the repo dropped it, not
  phase, so no canary).
* **Our parser's rule, still to be written** — Osteomancer Adept's dropped forage cost
  and the other clauses listed in ``fixtures/waits_for_a_rule.tsv``.

Every recovery and lane arm has a ``retirement_canary`` below: it reads the raw
phase record and fails RETIRE-READY once phase parses the clause.
"""

from __future__ import annotations

import pytest

from mtg_utils._card_ir.clause_grammar import parse_clause, scan_clause, static_token
from mtg_utils._card_ir.crosswalk import (
    keyword_action_events,
    keyword_counter_placements,
    keyword_resource_events,
    keyword_token_creations,
    tag_of,
)
from mtg_utils._card_ir.recovery import ALLOWLIST
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card, test_phase_records, test_signals


def _idents(name: str) -> set[str]:
    return {f"{s.key}|{s.scope}|{s.subject}" for s in test_signals(name)}


def _trees(name: str):
    return trees_for(test_card(name))


def _recovered(name: str) -> dict[str, list]:
    """``recovered_by`` token -> the recovered effect nodes on ``name``."""
    out: dict[str, list] = {}
    for t in _trees(name):
        for unit in t.units:
            for c in unit.effects:
                if c.recovered_by:
                    out.setdefault(c.recovered_by, []).append(c)
    return out


def _residues(name: str) -> list[tuple[str, str]]:
    """``(phase residue name, description)`` for every ``Unimplemented`` node in
    ``name``'s raw phase records."""
    out: list[tuple[str, str]] = []

    def walk(o: object) -> None:
        if isinstance(o, dict):
            if o.get("type") == "Unimplemented":
                out.append((o.get("name") or "", o.get("description") or ""))
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    for rec in test_phase_records(name):
        walk(rec)
    return out


def _residue_text(name: str, residue: str) -> str:
    """The description of ``name``'s one ``residue``-named residue."""
    (text,) = [d for n, d in _residues(name) if n == residue]
    return text


def _raw_tags(name: str) -> set[str]:
    tags: set[str] = set()

    def walk(o: object) -> None:
        if isinstance(o, dict):
            if isinstance(o.get("type"), str):
                tags.add(o["type"])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    for rec in test_phase_records(name):
        walk(rec)
    return tags


# ── keyword actions off a where-X binding: connive, amass, investigate ────────


def test_mask_of_the_schemer_connives():
    """CR 701.50a: the conniving permanent's controller draws, discards, and puts
    a +1/+1 counter on it for a nonland discard — the connive / discard / +1/+1
    reads a typed ``Connive`` node feeds (Raffine's Informant)."""
    (c,) = _recovered("Mask of the Schemer")["connive"]
    assert c.concept == "connive"
    assert tag_of(c.node) == "Unimplemented"  # phase's node, re-decorated in place
    events = [
        e for t in _trees("Mask of the Schemer") for e in keyword_action_events(t)
    ]
    assert [(e.tag, e.yours) for e in events] == [("Connive", True)]
    assert {
        "connive_makers|you|",
        "discard_makers|you|",
        "plus_one_makers|you|",
    } <= _idents("Mask of the Schemer")


# invariant: CR 701.47a: the Army is made
def test_fall_of_cair_andros_amasses():
    """CR 701.47a: amass creates a 0/0 Army when you control none and puts +1/+1
    counters on it."""
    assert {
        c for t in _trees("Fall of Cair Andros") for c in keyword_token_creations(t)
    } == {("Amass", "Army")}
    assert {"plus_one_makers|you|", "token_maker|you|Army", "amass_makers|you|"} <= (
        _idents("Fall of Cair Andros")
    )


# invariant: CR 701.16a: the Clue is made
def test_officious_interrogation_investigates():
    """CR 701.16a: "Investigate" means "Create a Clue token"."""
    assert [
        (c.concept, tag_of(c.node))
        for t in _trees("Officious Interrogation")
        for unit in t.units
        for c in unit.effects
    ] == [("investigate", "Investigate")]
    assert "clue_makers|you|" in _idents("Officious Interrogation")


# invariant: holds on the base; the card that keeps the investigate allowlist row
def test_antique_collectors_granted_investigate_is_recovered():
    """CR 701.16a: the Clue a quoted grant makes, parked by phase."""
    (c,) = _recovered("Antique Collector")["investigate"]
    assert c.concept == "investigate"


# invariant: the older read, on a card that still needs it
def test_a_binding_sentence_reads_the_verb_its_x_belongs_to():
    """Phase parks only "where X is …" and drops the verb X sizes. The recovery
    reads that verb from the binding's sentence, for every allowlisted verb:
    burn (Porcuparrot), a reanimation (Custodi Soulcaller), life loss
    (Insatiable Hemophage)."""
    assert "damage" in _recovered("Porcuparrot")
    assert "direct_damage|you|" in _idents("Porcuparrot")
    assert "reanimate" in _recovered("Custodi Soulcaller")
    assert "reanimator|you|" in _idents("Custodi Soulcaller")
    assert "lose_life" in _recovered("Insatiable Hemophage")
    assert "lifeloss_makers|opponents|" in _idents("Insatiable Hemophage")


def test_a_binding_sentence_reads_no_verb_x_does_not_size():
    """The X of "Destroy all artifacts you don't control, then exile the top X
    cards of your library, where X is …" (Anzrag's Rampage) sizes the exile:
    the sentence's first verb is not the binding's, and stays unread."""
    from mtg_utils._card_ir.recovery import _x_instruction

    anzrag = (
        "Destroy all artifacts you don't control, then exile the top X cards of "
        "your library, where X is the number of artifacts that were put into "
        "graveyards from the battlefield this turn."
    )
    assert _x_instruction(anzrag, ALLOWLIST) == "exile the top X cards of your library"
    # A sentence whose first instruction names X is read without its binding,
    # from the verb its comma-joined item opens on, and one that names no X is
    # not read at all.
    mask = (
        "Whenever equipped creature deals combat damage to a player, it connives "
        "X, where X is the amount of damage it dealt to that player."
    )
    assert _x_instruction(mask, ALLOWLIST) == "it connives X"
    assert _x_instruction("Draw a card, where X is the number of Elves", ALLOWLIST) is (
        None
    )


def test_anzrags_rampage_exiles_the_top_cards():
    """The exile Anzrag's Rampage's X sizes is in the card's tree."""
    assert [
        tag_of(c.node)
        for t in _trees("Anzrag's Rampage")
        for unit in t.units
        for c in unit.effects
        if c.concept == "exile_top"
    ] == ["ExileTop"]


def test_a_bindings_own_words_are_no_detail_of_the_verb():
    """Bound's "Return up to X cards from your graveyard to your hand, where X is
    the number of colors that creature was": it returns cards. The "creature" is
    what the binding counts, and the recovery never reads the binding."""
    assert "graveyard_return" in _recovered("Bound // Determined")
    idents = _idents("Bound // Determined")
    assert not any(i.startswith("creature_recursion|") for i in idents)


def test_a_binding_parked_twice_recovers_each_verb_once():
    """Starfleet Communicator grants "Whenever ~ attacks, draw X cards, then …
    put up to X land cards … onto the battlefield, where X is …", and phase
    parks the binding once per X. The quote has no unit of its own: its
    sentence is its granter's. The first residue reads the draw, the second
    the put (the ``n``-th residue reads the ``n``-th instruction naming X)."""
    from mtg_utils._card_ir.crosswalk import iter_nested_granted_effect_concepts

    granted = [
        c
        for t in _trees("Starfleet Communicator")
        for unit in t.units
        for c in iter_nested_granted_effect_concepts(unit.node)
    ]
    assert [c.recovered_by for c in granted if c.recovered_by] == ["draw", "reanimate"]
    assert sum(tag_of(c.node) == "Unimplemented" for c in granted) == 2


def test_foul_renewal_binding_is_rewritten_before_recovery():
    """Foul Renewal's "Target creature gets -X/-X until end of turn, where X is …"
    was read by the ``debuff`` row off its binding's sentence (CR 613.4c); the
    parked pump row (``misparsed_shapes._parked_pump``, a targeted subject) now
    types the pump first, so no binding is left to recover."""
    assert "debuff" not in _recovered("Foul Renewal")


def test_a_parked_class_cost_reduction_recovers_nothing():
    """Commander Liara Portyr's "spells you cast from exile this turn cost {X}
    less to cast, where X is …" is parked whole, and its binding once more by
    itself. The second residue is the first's own binding, and reads nothing;
    the first is a class cost reduction, no cast permission
    (``clause_grammar.class_cost_reduction``), so nothing recovers."""
    liara = _recovered("Commander Liara Portyr")
    assert {token: len(nodes) for token, nodes in liara.items()} == {}


def test_a_parked_scry_x_reads_its_own_clause():
    """Erestor of the Council's "scry X, where X is …" was a ``where_x_binding``
    residue through phase v0.104.0; v0.118.0 parks the whole clause as its own
    residue, which the scry row reads like any parked verb."""
    sentence = "You scry X, where X is the number of opponents"
    assert (parse_clause(sentence) or scan_clause(sentence)) == "scry"
    assert not any(
        n == "where_x_binding" for n, _ in _residues("Erestor of the Council")
    )
    assert "scry" in _recovered("Erestor of the Council")


def test_commence_the_endgame_amass_stays_on_the_keyword_fallback():
    """Commence the Endgame's "then amass Zombies X" is folded into the Draw node's
    description — no residue for recovery to read (a dropped clause), so it keeps
    the Scryfall keyword-array fallback (``amass_makers``) and the canary in
    ``tests/deck-forge/test_serve_idents_token_makers.py``."""
    assert "amass" not in _recovered("Commence the Endgame")
    assert not any(n == "where_x_binding" for n, _ in _residues("Commence the Endgame"))
    assert "amass_makers|you|" in _idents("Commence the Endgame")


# ── devour ────────────────────────────────────────────────────────────────────


def test_thromok_devours():
    """CR 702.82a: "Devour N" means "… This permanent enters with N +1/+1 counters
    on it for each creature sacrificed this way"."""
    assert parse_clause("Devour X, where X is the number of creatures") == "devour"
    assert [c.concept for c in _recovered("Thromok the Insatiable")["devour"]] == [
        "devour"
    ]
    assert ("devour", "P1P1") in {
        p
        for t in _trees("Thromok the Insatiable")
        for p in keyword_counter_placements(t)
    }
    assert {"plus_one_makers|you|", "has_devour|you|", "sacrifice_outlets|you|"} <= (
        _idents("Thromok the Insatiable")
    )


# ── energy ────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "name",
    ["Overclocked Electromancer", "Robobrain War Mind", "The Motherlode, Excavator"],
)
def test_getting_energy_is_an_energy_maker(name):
    """CR 107.14: {E} is one energy counter; "you get X {E}" / "an amount of {E}
    equal to …" makes energy."""
    assert [c.concept for c in _recovered(name)["gain_energy"]] == ["gain_energy"]
    assert "energy_makers|you|" in _idents(name)


@pytest.mark.parametrize(
    ("name", "residue"),
    [
        ("Salvation Colossus", "unknown"),
    ],
)
def test_paying_energy_is_energy_matters(name, residue):
    """CR 107.14: "To pay {E}, a player removes one energy counter from
    themselves" — a cost paid in {E} wants the makers (unearth, CR 702.84a)."""
    assert static_token(_residue_text(name, residue)) == "energy_payment"
    assert [c.concept for c in _recovered(name)["energy_payment"]] == ["pay_energy"]
    assert ("energy", "matters") in {
        (e.resource, e.side) for t in _trees(name) for e in keyword_resource_events(t)
    }
    assert "energy_matters|you|" in _idents(name)


@pytest.mark.parametrize(
    ("name", "typed"),
    [
        # "Replicate—Pay {E}{E}{E}" (CR 702.56a)
        ("Reiterating Bolt", "PayEnergy"),
        # "Activate only if you've paid or lost four or more {E} this turn"
        ("Izzet Generatorium", "EnergyPaidOrLostThisTurn"),
    ],
)
def test_energy_paid_in_phases_own_nodes_is_energy_matters(name, typed):
    """The same payment (CR 107.14) phase types itself since v0.148.0."""
    assert typed in _raw_tags(name)
    assert "energy_matters|you|" in _idents(name)


@pytest.mark.parametrize(
    "name", ["Izzet Generatorium", "Aether Refinery", "Winding Constrictor"]
)
def test_more_of_what_you_get_is_an_energy_maker_and_no_doubler_of_counters(name):
    """ "If you would get one or more {E}, you get that many plus one {E} instead": the
    replacement adds to the resource (CR 614.1a; {E} is a counter a player has, CR
    107.14), so its card is a maker of it. Those counters are on a player, so a
    planeswalker's loyalty is not among them. The recovery seam still makes no gain of
    its own out of the line."""
    assert "gain_energy" not in _recovered("Izzet Generatorium")
    assert "energy_makers|you|" in _idents(name)
    assert "counter_doubling|you|loyalty" not in _idents(name)


# invariant: an unread line says nothing wrong, and a read one may not either
@pytest.mark.parametrize("name", ["Izzet Generatorium", "Aether Refinery"])
def test_more_energy_multiplies_no_counters_on_permanents(name):
    assert not {"counter_doubling|you|", "counter_replace_bonus|you|"} & _idents(name)


# invariant: the other side of the read that tells a player's counters apart
def test_who_puts_counters_is_not_who_gets_them():
    """Vorinclex, Monstrous Raider: "If you would put one or more counters on a
    permanent or player": phase names you there too, as the one who puts them."""
    held = _idents("Vorinclex, Monstrous Raider")
    assert "counter_doubling|you|loyalty" in held
    assert "energy_makers|you|" not in held


def test_energy_payment_names_energy():
    """Grammar machinery: a payment counts only when it names {E}."""
    assert static_token("Pay {2}: Draw a card") is None
    assert static_token("you may pay {E}{E}") == "energy_payment"


# ── foretell ──────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "name",
    ["Ethereal Valkyrie", "Karfell Harbinger", "Ranar the Ever-Watchful"],
)
def test_foretell_residues_are_foretell_makers(name):
    """CR 702.143a: foretell — Valkyrie's "Its foretell cost is …" (the card it
    exiles becomes foretold), Karfell's foretell-only mana, Ranar's "costs {0} to
    foretell". Each recovers as a foretell decorated like a cast from exile."""
    (c,) = _recovered(name)["foretell"]
    assert c.concept == "cast_from_zone"
    assert "foretell_makers|you|" in _idents(name)


# ── Treasure: Jetmir's Fixer ──────────────────────────────────────────────────


def test_jetmirs_fixer_cares_about_treasure_mana():
    """Jetmir's Fixer's "If mana from a Treasure was spent to activate this
    ability, put a +1/+1 counter on ~ instead": the condition
    ``_card_ir.parked_sentences`` types names the Treasure."""
    assert "place_counter" not in _recovered("Jetmir's Fixer")
    assert "treasure_matters|you|" in _idents("Jetmir's Fixer")


# ── Superfriends: Tomik's affinity for planeswalkers ─────────────────────────


def test_affinity_for_planeswalkers_is_a_superfriends_payoff():
    """CR 702.41a: "Affinity for [text]" means "This spell costs {1} less to cast
    for each [text] you control" — Tomik wants planeswalkers on your board; an
    affinity for artifacts (Frogmite) says nothing about planeswalkers."""
    (tomik,) = _trees("Tomik, Wielder of Law")
    assert ("Affinity", ("Planeswalker",)) in tomik.card_keyword_types
    assert "superfriends_matters|you|" in _idents("Tomik, Wielder of Law")
    (frogmite,) = _trees("Frogmite")
    assert frogmite.card_keyword_types == (("Affinity", ("Artifact",)),)
    assert "superfriends_matters|you|" not in _idents("Frogmite")


# ── Food: Osteomancer Adept (a bridge row) ────────────────────────────────────


def test_osteomancer_adept_forages_by_its_typed_cost():
    """CR 701.61a: to forage is to exile three cards from your graveyard or
    sacrifice a Food — a Food payoff. phase drops the cost, so a read of it
    belongs to our parser, not to a bridge."""
    assert "food_matters|you|" in _idents("Osteomancer Adept")


# ── retirement canaries ───────────────────────────────────────────────────────

_PARKED = [
    # (card, phase residue name, the recovered token that reads it, the typed tag
    #  phase would emit for the clause — None where the residue is the only
    #  evidence — and what to delete once phase parses it)
    ("Mask of the Schemer", "where_x_binding", "connive", "Connive", "connive"),
    (
        "Antique Collector",
        "unparsed_condition",
        "investigate",
        "Investigate",
        "investigate",
    ),
    ("Thromok the Insatiable", "unknown", "devour", None, "devour"),
    (
        "Overclocked Electromancer",
        "unparsed_quantity",
        "gain_energy",
        "GainEnergy",
        "gain_energy",
    ),
    (
        "Robobrain War Mind",
        "unparsed_verb_arguments",
        "gain_energy",
        "GainEnergy",
        "gain_energy",
    ),
    (
        "The Motherlode, Excavator",
        "unparsed_verb_arguments",
        "gain_energy",
        "GainEnergy",
        "gain_energy",
    ),
    ("Salvation Colossus", "unknown", "energy_payment", "PayEnergy", "energy_payment"),
    ("Ethereal Valkyrie", "unrecognized_clause_head", "foretell", None, "foretell"),
    ("Karfell Harbinger", "unparsed_verb_arguments", "foretell", None, "foretell"),
    ("Ranar the Ever-Watchful", "static_structure", "foretell", None, "foretell"),
]


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "residue", "token", "tag", "workaround"),
    _PARKED,
    ids=[p[0] for p in _PARKED],
)
# invariant: holds on the base; batch P only takes the clause it typed out of the list
def test_resource_clause_still_parked_canary(name, residue, token, tag, workaround):
    """phase v0.104.0 parks each clause as the named residue, the recovery token
    reads it, and phase emits no typed node for it. Once phase parses the clause
    (the residue goes, or the typed node arrives), the workaround is spare: the
    allowlist row and its ``crosswalk.reads._RECOVERED_TOKEN_READS`` entry, if no
    other card still needs them."""
    retire = f"{name}: RETIRE-READY — phase now parses its {residue} clause; delete {workaround}"
    assert any(n == residue for n, _ in _residues(name)), retire
    assert token in _recovered(name), retire
    assert tag is None or tag not in _raw_tags(name), retire


# ── Phase v0.133.0's block: the where-X leftovers ──────────────────────────────


# invariant: a canary on phase's own record; one card left it
@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    ("name", "tokens", "idents"),
    [
        # "Shuffle your library, then exile the top X cards … you may play lands
        # and cast spells from among cards exiled this way": impulse draw
        ("Magus of the Mind", {"exile": 1}, {"impulse_top_play|you|"}),
    ],
)
def test_where_x_leftover_canary(name, tokens, idents):
    """The where-X recovery reads the effect of a typed trigger without its
    condition ("deals combat damage" is no part of the effect), the ``n``-th of a binding's residues as the ``n``-th instruction
    naming X, and "the top X cards" after an instruction on your library as
    your library's top. Fails once phase types the verbs: then delete the
    case."""
    assert any(n == "where_x_binding" for n, _ in _residues(name)), (
        f"where-X leftover: RETIRE-READY — phase types {name}'s X verbs. Delete "
        "this case."
    )
    recovered = _recovered(name)
    assert {t: len(recovered.get(t, ())) for t in tokens} == tokens
    assert idents <= _idents(name)


def test_niv_mizzet_guildpacts_three_verbs_are_read():
    assert [
        c.concept
        for t in _trees("Niv-Mizzet, Guildpact")
        for unit in t.units
        for c in unit.effects
    ] == ["deal_damage", "draw", "gain_life"]
    assert {"direct_damage|you|", "card_draw_engine|you|", "lifegain_makers|you|"} <= (
        _idents("Niv-Mizzet, Guildpact")
    )


def test_a_typed_triggers_condition_is_no_part_of_its_effect():
    from mtg_utils._card_ir.recovery import _x_instruction

    niv = (
        "Whenever ~ deals combat damage to a player, it deals X damage to any "
        "target, target player draws X cards, and you gain X life, where X is the "
        "number of different color pairs among permanents you control."
    )
    assert _x_instruction(niv, ALLOWLIST, after=43) == "it deals X damage to any target"
    assert _x_instruction(niv, ALLOWLIST, nth=1, after=43) == (
        "target player draws X cards, and you gain X life"
    )
    magus = (
        "Shuffle your library, then exile the top X cards, where X is one plus "
        "the number of spells cast this turn."
    )
    assert _x_instruction(magus, ALLOWLIST) == ("exile the top X cards of your library")
