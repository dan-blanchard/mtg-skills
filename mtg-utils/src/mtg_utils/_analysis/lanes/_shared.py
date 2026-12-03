"""Helpers and constants shared across the lane-family modules (split from
crosswalk_signals.py — see this package's ``__init__``)."""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence

from mtg_utils._analysis.signal_base import Signal, _clauses
from mtg_utils._card_ir.crosswalk import (
    ARTIFACT_TOKEN_SUBTYPES,
    CHOSEN_PLAYER_SCOPE,
    LAND_SUBTYPE_WORDS,
    OPPONENT_ACTOR_TAGS,
    TARGET_BACKREF_TAGS,
    TARGETED_PLAYER_TAGS,
    YOU_AND_OPPONENT_SCOPE,
    AbilityUnit,
    ConceptNode,
    ConceptTree,
    effect_facing_player,
    effect_filter,
    effect_owner_optional,
    effect_owner_player_scope,
    filter_controller,
    filter_core_types,
    filter_inzone_zones,
    filter_owned_controller,
    filter_predicates,
    filter_subtypes,
    iter_typed_nodes,
    root_target_filter,
    scoped_player_scope,
    tag_of,
    trigger_scope,
    trigger_subject_scope,
)
from mtg_utils._card_ir.crosswalk.reads import (
    ANY_PLAYER_SCOPE,
    chooses,
    effect_offered_to,
    effect_owner_voted_for,
)
from mtg_utils._card_ir.mirror.runtime import (
    MISSING,
    MirrorVariant,
    TypedMirrorNode,
)
from mtg_utils._card_ir.recovery import (
    CARD,
    IMPERATIVE,
    SELF,
    TARGETED,
    THEIRS,
    YOURS,
    done_by_another,
    recovered_on,
)

# The b13 conferred-grant / condition-payoff raw anchors (soulbond / undying /
# changeling / cascade / the Stage-3b madness/affinity/mutate re-categorizers)
# were T9-finalize folded to bucket-B tree_synthesis arms
# (``_arm_b13_raw_anchor`` / ``_arm_b13_node_anchor``); the pinned regexes now
# live there, imported single-source from project.py's ``_narrow_*`` marker
# sources.
# W3 batch-3 (ADR-0038, combat-coercion cluster): the per-effect "attacks …
# if able" clause grammar (CR 508.1d) that supplement.py's
# ``_recover_static_pattern`` uses to reclassify a bucket-B Unimplemented
# clause — imported single-source (never re-typed) so the crosswalk's
# ``_kept(tree)`` text-idiom fallback reproduces the SAME clause the legacy
# recovery grammar already tokenizes, no new grammar/verb/arm added.
#
# ADR-0038 W3 batch 3 — clone_makers back-reference recovery reuses the
# legacy ``_recover_clone_subjects`` text-scan (CR 707.2's copied-type word
# right after "copy of") single-source from the OLD projection's own
# supplement pass, rather than re-deriving an equivalent regex here.
#
# ADR-0038 W3 batch 4 (draw-etb-tokens cluster) — topdeck_stack's
# back-reference (ParentTarget/TrackedSet/ExiledBySource/untyped-Or) direction
# disambiguation reuses the legacy ``_topdeck_stack_self`` self-anchor scan
# ("on top of your library" / "top of your library in any order") verbatim,
# single-source from the OLD projection's own supplement pass — the SAME
# idiom legacy's own comment documents as necessary because phase's
# PutAtLibraryPosition/Dig carry NO library-owner field at all, so a self
# top-stack (Scroll Rack) and an opponent-library tuck (Cruel Fate, Sealed
# Fate) are byte-identical nodes; the self/opponent split lives only in
# oracle text.
#
# ADR-0038 W3 batch 6 (combat-trio) — combat_damage_matters/combat_damage_to_opp's
# bare-quoted-grant residual tail (a trigger QUOTED inside an activated ability
# / one-shot grant, a "would deal combat damage" REPLACEMENT, or the passive
# "was dealt combat damage by" reference — Predators' Hour, Sokrates, Steel
# Hellkite, the Unfinity Sticker Sheet TK-templates) reuses the legacy
# ``combat_damage_recipients_from_text`` recipient-recovery scan verbatim,
# single-source from the OLD projection's own supplement pass (public
# specifically for this kind of reuse per its own docstring) — the SAME
# synthetic-trigger recovery ``old_ir_for`` itself runs when phase leaves the
# combat-damage connect wholly unstructured. CR 510.1b/510.1c/510.2/615.
# The b15 opponent_counter_grant co-tap anaphora fallback (the supplement's
# tap-opp combinators) was T9-finalize folded to the
# ``_arm_opponent_counter_grant`` bucket-B synth arm; the combinators now
# live in tree_synthesis.py, imported single-source from supplement.py.
# The Tier-1 death_matters arms (ADR-0036/0037) share the LIVE structural reads
# with the ``tree_synthesis`` bucket-B gap gate — one source, no drift: the morbid
# creature-death state check and the ``CreatureDying`` trigger-doubler.
# ADR-0038 W3 batch 4 — topdeck_stack's fallback for an idiom with NO
# topdeck_stack node at all (Leashling/Penance/Hidden Retreat's
# activation-cost put; Munda, Ambush Leader's/Diabolic Vision's modal
# reveal-then-place ``Dig``) reuses the legacy kept-mirror
# TOPDECK_STACK_SWEEP_REGEX verbatim, single-source from ``_sweep_detectors``
# (a sibling ``_deck_forge`` module, no import cycle) — narrower than the
# self-anchor scan on purpose (see ``_topdeck_stack``'s docstring).
#
# ADR-0038 W3 batch 6 (combat-trio) — combat_damage_matters/combat_damage_to_opp's
# bare-quoted-grant residual tail (Predators' Hour, Sokrates, Steel Hellkite's
# passive "was dealt combat damage by" filter, the Unfinity Sticker Sheet
# templates) reuses the legacy ``COMBAT_DAMAGE_TO_OPP_DS_GRANT_REGEX`` LOW-
# confidence double-strike-grant mirror verbatim (Raphael/Blade Historian/
# Berserkers' Onslaught — a disjoint, corpus-bounded 3-card class).
# The b12 SANCTIONED byte-identical mirror ports import the LIVE constants
# (never re-typed copies): the pinned shared sources from _sweep_detectors,
# and the private live mirrors/kind-sets now homed in text_reads / signal_base
# (the _resolve_subject precedent) — one source, zero drift.

# Cast-from-graveyard keyword family (CR 601.3 / 702.62a …) — a card that re-casts
# ITSELF from a graveyard PERFORMS self-recursion → ``graveyard_makers`` you. A
# Scryfall keyword field-lookup (the live ``_IR_KEYWORD_MAP`` survivors): these are
# NOT a ``ChangeZone`` effect (phase carries them on castable-zone metadata, no
# effect node), so the structural substrate cannot read them — re-introducing them
# structurally is impossible, dropping them a regression (checklist #3).
_GY_CAST_KEYWORDS: frozenset[str] = frozenset(
    {
        "flashback",
        "escape",
        "disturb",
        "embalm",
        "eternalize",
        "encore",
        "aftermath",
        "retrace",
        "jump-start",
        "recover",
        "unearth",
        # CR 702.180a: "You may cast this card from your graveyard by paying
        # [cost] …"; CR 702.187b: "As long as you discarded this card this turn,
        # you may cast it from your graveyard by paying [cost] …" (702.187c: a
        # costless mayhem plays it from your graveyard).
        "harmonize",
        "mayhem",
    }
)

# Graveyard-payoff keyword family (CR 702.51 dredge / 702.66 delve / 702.91
# scavenge) — a card that CONSUMES a stocked graveyard as fuel → ``graveyard_matters``
# you. Keyword field-lookup, same survivor rationale.
_GY_MATTERS_KEYWORDS: frozenset[str] = frozenset({"dredge", "delve", "scavenge"})

# A keyword grant that is a drawback never names a keyword-grant subject:
# defender (CR 702.3b: "A creature with defender can't attack") and cumulative
# upkeep (CR 702.24a: an increasing cost, else sacrifice it — Mana Chains). Nor
# does phase's ``Unknown`` placeholder, which names no keyword (Concerted Effort),
# or decayed (CR 702.147a: "This creature can't block" and a sacrifice after it
# attacks — a decayed counter, CR 122.1b).
_DRAWBACK_GRANT_KW: frozenset[str] = frozenset(
    {"defender", "cumulative upkeep", "unknown", "decayed"}
)

# Equipment / Aura / Role subtypes that mark a voltron build-around (CR 301.5 /
# 303.4 / 702.5). Mirrors the deleted ``_signals_regex``'s ``_EQUIP_AURA_SUBTYPES``
# (+ Role, a Aura subtype phase carries on Virtuous Role tokens).
_VOLTRON_SUBTYPES: frozenset[str] = frozenset({"aura", "equipment", "role"})

# Attachment-STATE predicate tags (CR 301.5c / 303). Mirrors
# the deleted ``_signals_regex``'s ``_ATTACHMENT_PREDICATES``.
_ATTACHMENT_PREDS: frozenset[str] = frozenset(
    {"AttachedToRecipient", "HasAnyAttachmentOf", "HasAttachment"}
)

# EquippedBy / EnchantedBy mark BOTH an Equipment/Aura's OWN self-referential
# payload ("Equipped creature gets +X/+X" — every Equipment ever printed) AND
# a genuine SEPARATE collective payoff ("Each equipped creature and Equipment
# you control gains deathtouch" — Hemlock Vial; "Equipped creatures you
# control gain indestructible" — Resistance Reunited). The two are gated by
# the CARD'S OWN type: a card that is itself an Equipment/Aura using its own
# EquippedBy/EnchantedBy static is the payload (excluded, CR 301.5c/303.4b);
# a non-Equipment/non-Aura card using the SAME tag is a real build-around.
_SELF_PAYLOAD_SUBTYPE: dict[str, str] = {
    "EquippedBy": "equipment",
    "EnchantedBy": "aura",
}


def _voltron_collective_preds(filt: object, self_subtypes: frozenset[str]) -> set[str]:
    """Attachment-STATE predicate tags on ``filt`` that count as a voltron_
    matters tell: the unconditional set (:data:`_ATTACHMENT_PREDS`) plus an
    EquippedBy/EnchantedBy predicate gated OFF when the tree's own card is
    the matching Equipment/Aura (the self-payload exclusion)."""
    out: set[str] = set()
    for p in filter_predicates(filt):
        if p in _ATTACHMENT_PREDS or (
            p in _SELF_PAYLOAD_SUBTYPE and _SELF_PAYLOAD_SUBTYPE[p] not in self_subtypes
        ):
            out.add(p)
    return out


# Core-type → matters lane. A composite (Artifact AND/OR Enchantment) subject fires
# BOTH. Mirrors the deleted ``_signals_ir``'s identically-named ``_TYPE_MATTERS_LANE``.
_TYPE_MATTERS_LANE: dict[str, str] = {
    "Artifact": "artifacts_matter",
    "Enchantment": "enchantments_matter",
}

# Effect/owner scopes that count as "your" resource for a maker lane.
YOU_EACH = ("you", "each")

# Phase ``produced.type`` values that are intrinsically FIXING (a choice of ≥2
# colors / any-color / any-type) — mirrors ``project._FIXING_PRODUCED_TYPES``. A
# land whose ramp is fixing is real ramp, not the mana base. CR 106.1 / 605.1a.
_FIXING_PRODUCED_TYPES: frozenset[str] = frozenset(
    {
        "AnyInCommandersColorIdentity",
        "AnyTypeProduceableBy",
        "ChoiceAmongCombinations",
        "ChosenColor",
        "OpponentLandColors",
        "DistinctColorsAmongPermanents",
        "AnyOneColorAmongPermanents",
        "ChoiceAmongExiledColors",
    }
)


# ── Batch-12 mirror constants + census sets ──────────────────────────────────
# (the entered_attacker ``ENTERED_ATTACKER_REGEX`` mirror and the Johan word
# mirror were ADR-0036/0037 folded — entered_attacker to a fully structural
# read (see ``_entered_attacker``), exert_matters's Johan residual to the
# ``tree_synthesis`` stage's ``_JOHAN_MIRROR``-relocated
# ``synth_exert_matters`` bucket-B arm. The manland sibling — land_protection
# — was likewise folded earlier; see ``_arm_manland``.)

# Reminder-text strip — the same paren-substitution the live path applies to
# build ``kept_oracle`` (the deleted ``_signals_ir``'s line ~11091).
_REMINDER_RX = re.compile(r"\([^)]*\)")

# Land subtype words the land-animate arms accept when the animated filter
# names the land by SUBTYPE ("target Forest" — Awakener Druid). CR 205.3i's list
# (``crosswalk.reads.LAND_SUBTYPE_WORDS``) less Town and Planet, which postdate
# these arms: widening it would move their population.
_LAND_SUBTYPE_WORDS: frozenset[str] = LAND_SUBTYPE_WORDS - {"planet", "town"}


def _names_lands(filt: object) -> bool:
    """Whether an object filter names lands: the Land card type, or a land
    subtype (:data:`_LAND_SUBTYPE_WORDS` — "target Forest", "all Forests")."""
    return "Land" in filter_core_types(filt) or bool(
        {t.lower() for t in filter_subtypes(filt)} & _LAND_SUBTYPE_WORDS
    )


def _kept(tree: ConceptTree) -> str:
    """The reminder-stripped face oracle — the b12 mirror ports' scan text."""
    return _REMINDER_RX.sub(" ", tree.oracle or "")


def _self_ref_key(text: str, self_refs: Sequence[str]) -> str:
    """``text`` lowercased up to its first quoted grant, past a leading ability
    or flavor word ("Constellation — ", "Starscourge — ": CR 207.2c / 207.2d,
    italic labels phase's description leaves off), with each way the card
    names itself read as "~" — the form phase writes a description in."""
    key = text.partition('"')[0].strip().lower()
    label, dash, rest = key.partition(" — ")
    if dash and not any(ch in label for ch in ",.:;") and len(label.split()) <= 4:
        key = rest
    for ref in self_refs:
        key = key.replace(ref, "~")
    return key


def unclaimed_clauses(
    tree: ConceptTree, claimed: Iterable[object], descriptions: Iterable[str] = ()
) -> list[str]:
    """The card's kept clauses (:func:`_kept`, split by ``_clauses``) minus each
    clause a typed read already claimed: one that sits inside the description
    of a ``claimed`` node (an ability unit's node, a static def), or inside one
    of ``descriptions`` (a modal mode's, which its node doesn't carry). A text
    mirror reads only what's left, so a typed reading of an ability wins over
    the mirror's reading of the same words.

    A clause line and a description are compared by :func:`_self_ref_key`: up
    to the first quoted grant, lowercased, past an ability-word label, with
    the card's own name, its short name and "this <type>" read as phase's "~"."""
    clauses = _clauses(_kept(tree))
    descs = [
        d
        for node in claimed
        if isinstance(d := getattr(node, "description", None), str)
    ]
    descs += [d for d in descriptions if d]
    if not descs:
        return clauses
    name = (tree.name or "").lower()
    self_refs = [
        ref for ref in (name, name.split(",", maxsplit=1)[0].strip()) if ref
    ] + [
        f"this {word.lower()}"
        for word in (
            *tree.card_types,
            *tree.card_subtypes,
            "permanent",
            "card",
            "spell",
        )
    ]
    keys = [_self_ref_key(d, self_refs) for d in descs]

    def claimed_line(line: str) -> bool:
        key = _self_ref_key(line, self_refs)
        return bool(key) and any(key in k for k in keys)

    # A clause can run across an ability line with no full stop ("Flying\nWhen
    # this creature enters, …"), so each of its lines is matched on its own.
    out = []
    for cl in clauses:
        kept = [line for line in cl.split("\n") if not claimed_line(line)]
        if kept:
            out.append("\n".join(kept))
    return out


# W3 batch-3 (ADR-0038, combat-coercion cluster) — the shared discriminator
# for the "attacks … if able" family of bucket-B text idioms
# (forced_attack's ``_FORCE_ATTACK``/``_FORCE_ATTACK_REF``, goad_makers'
# ``_GOAD_STYLE_FORCE``): a raw whole-face ``_kept(tree)`` scan can't tell a
# genuine self/team/targeted attack compulsion apart from two false-positive
# classes, both excluded PER-CLAUSE (the period-delimited sentence
# containing the match — a card can genuinely carry a real compulsion AND
# an unrelated excluded clause in DIFFERENT abilities, Magnetic Web's own
# "attack if able" team force + its SEPARATE "block that creature … if
# able" ForceBlock trigger, so a whole-tree/whole-card gate over-excludes):
#
# * ForceBlock — "Whenever ~ attacks, target creature … blocks it this
#   combat if able" (Avalanche Tusker, Fighter Class, Grappling Hook,
#   Impetuous Devils, Tower Above, Magnetic Web's 2nd trigger, Tolsimir's
#   "blocks that Wolf") is CR 509.1c's provoke-style force-a-BLOCK, a
#   narrower mechanic legacy keeps out of forced_attack/goad_makers
#   entirely — "attacks" here is only the TRIGGER condition; the compelled
#   action is "block(s) it/that <noun>/…", always a pronoun/demonstrative
#   back-reference to the ATTACKER, never the disjunctive same-subject
#   "attacks OR blocks" of a genuine compulsion (Boros Battleshaper's
#   GRANTED AddStaticMode MustAttack+MustBlock combo, Iron Golem's OWN
#   combo — legacy DOES fire force_attack for the former, the
#   ``self_combo`` structural check below excludes the latter). Detected by
#   "block(s) it/that <noun>/them/him/her" in the SAME clause as the match.
# * Created-token — "create … tokens … that attack … if able" (Furygale
#   Flocking) is the SAME LastCreated-style exclusion the structural
#   MustAttack arm applies (the compulsion belongs to a fresh token, not
#   the card's own engine — the Legion Warboss / Howlsquad Heavy
#   precedent). Detected by a "token(s)" word anywhere in the same clause.
_FORCE_BLOCK_SHAPE_RX = re.compile(
    r"\bblocks?\s+(?:it\b|that \w+\b|them\b|him\b|her\b)", re.IGNORECASE
)
_TOKEN_WORD_RX = re.compile(r"\btokens?\b", re.IGNORECASE)


def _sentence_span(text: str, start: int, end: int) -> str:
    """The period-delimited clause containing ``text[start:end]``."""
    prev = text.rfind(".", 0, start)
    nxt = text.find(".", end)
    lo = prev + 1 if prev != -1 else 0
    hi = nxt if nxt != -1 else len(text)
    return text[lo:hi]


def _attack_compulsion_hit(kept: str, *patterns: re.Pattern[str]) -> bool:
    """True when one of ``patterns`` matches a genuine attack compulsion
    clause in ``kept`` — excludes the ForceBlock and created-token false
    positives (see the module comment above), gated per-CLAUSE so an
    unrelated excluded clause elsewhere on the same card never suppresses a
    real compulsion."""
    for rx in patterns:
        m = rx.search(kept)
        if m is None:
            continue
        span = _sentence_span(kept, m.start(), m.end())
        if _FORCE_BLOCK_SHAPE_RX.search(span) or _TOKEN_WORD_RX.search(span):
            continue
        return True
    return False


# player_scope actor tags that are NOT the ability's controller (an edict makes
# someone ELSE sacrifice; the controller never does). CR 701.21a / 800.4a.
# ``CHOSEN_PLAYER_SCOPE`` is a player the card picks out — the actor
# ``effect_owner_player_scope`` reads off a vote's "each player who chose X" or a
# villainous choice's "that player" (Damocles Base), an edict on whom lands on an
# opponent like a "target player sacrifices" filter. (Friend-or-foe's foes read
# ``Opponent``, its friends you.)
_EDICT_ACTORS: frozenset[str] = frozenset(
    {
        *OPPONENT_ACTOR_TAGS,
        "All",
        "EachPlayer",
        "Each",
        CHOSEN_PLAYER_SCOPE,
        YOU_AND_OPPONENT_SCOPE,
    }
)


def _edict_scope(owner_tag: str | None) -> str:
    """An edict actor tag → lane scope (CR 701.21a). An opponent actor → opponents; a
    symmetric each-player actor → each (mirrors ``_ir_scope`` opp/each); a player
    the card picks out → opponents, like a ``TargetPlayer`` controller."""
    if owner_tag in OPPONENT_ACTOR_TAGS or owner_tag in (
        CHOSEN_PLAYER_SCOPE,
        YOU_AND_OPPONENT_SCOPE,  # "You and that player each sacrifice"
    ):
        return "opponents"
    return "each"


def _sac_actor_scope(
    node: TypedMirrorNode, unit: AbilityUnit | None = None, *, rules: bool = False
) -> str | None:
    """The edict scope of a ``Sacrifice`` effect from its sacrificed filter's
    CONTROLLER (CR 701.21a — a player only sacrifices a permanent THEY control, so the
    controller IS the forced actor). An opponent / target-player controller →
    opponents; an each/all-player controller → each; a ``ScopedPlayer`` ("that player
    sacrifices") resolves by the trigger's turn constraint
    (:func:`scoped_player_scope`) so a symmetric each-player upkeep edict (Braids,
    Smokestack) scopes /each, not /opponents; a ``You`` controller (a you-sac outlet —
    Mycoloth) or none (an unscoped/bare-self sac) → ``None`` (not an edict via this
    arm).

    b3 recall — two more forced-actor controllers, both gated on a TRIGGER origin
    (the adjudicated "trigger-wrapped true edict" the direct opp/each arm misses):
    ``DefendingPlayer`` (Annihilator N — CR 702.85a, the defending player
    sacrifices N permanents of their choice: Breaker of Creation, Artisan of
    Kozilek) → opponents; ``ParentTargetController`` ("that [dying creature]'s
    controller sacrifices …" — Burning Sands) → each, matching the live IR scope
    (symmetric across whoever's permanent left). The trigger gate excludes an
    activated/spell OPTIONAL "may sacrifice a land" downside (Chain of Vapor —
    ParentTargetController, an optional bounce rider, not an edict)."""
    ctrl = filter_controller(effect_filter(node))
    if ctrl == "ScopedPlayer":
        # a villainous choice's "They sacrifice …" names the facing player
        # (Damocles Base; Midnight Crusader Shuttle's defending player).
        facing = effect_facing_player(getattr(unit, "node", None), node)
        if facing is not None:
            return _edict_scope(facing)
        if rules:
            if unit is None or unit.origin != "trigger":
                return _targeted_players(unit)
            if trigger_scope(unit.node) == "opponents":
                # "Whenever an opponent searches their library, that player
                # sacrifices …" (Ob Nixilis, Unshackled)
                return "opponents"
        return scoped_player_scope(unit)
    # phase v0.86.0: "target opponent" is its own ``TargetOpponent`` tag (283 → 285
    # TargetPlayer, 38 → 83 TargetOpponent across the card-data) — the same forced
    # actor as before, one tag narrower.
    if rules and ctrl == "TargetPlayer":
        return TARGETED_PLAYERS  # a target player can be you
    if ctrl in (
        "Opponent",
        "Opponents",
        "EachOpponent",
        "TargetPlayer",
        "TargetOpponent",
        # "that player … then sacrifices" after an effect aimed at them (Nicol
        # Bolas, Planeswalker's "that player … discards seven cards, then
        # sacrifices seven permanents"): phase v0.131.0 names the player on
        # the sacrificed filter.
        "DeclaredPlayer",
    ):
        return "opponents"
    if ctrl == "ChosenPlayer":
        # "Choose an opponent. That player sacrifices a creature of their
        # choice" (Myrkul's Edict's d20 row, the one Commander-legal card that
        # names a chosen player on a sacrificed filter, phase v0.133.0): the
        # chosen opponent's own creature (CR 701.21a). A card that let you
        # choose any player would need the choice's own filter read here.
        return "opponents"
    if ctrl in ("All", "EachPlayer", "Each"):
        return "each"
    if unit is not None and getattr(unit, "origin", None) == "trigger":
        if ctrl == "DefendingPlayer":
            return "opponents"
        if ctrl in ("ParentTargetController", "EventTargetController"):
            return "each"
    elif unit is not None and ctrl == "ParentTargetController":
        # A spell's or ability's "its controller sacrifices" — the controller of
        # what it acted on (Feast of Worms' destroyed land, Liliana of the Veil's
        # piles) — unless they MAY (Chain of Vapor's bounce rider). A "for each
        # creature, its controller" loop is every player (Fade Away's ruling:
        # "each player counts up the number of creatures they control").
        if effect_owner_optional(unit.node, node):
            return None
        loops = getattr(unit.node, "repeat_for", MISSING) not in (MISSING, None)
        if loops:
            return "each"
        # the controller of what it acted on, who can be you (Liliana of the
        # Veil's "Separate all permanents target player controls")
        return TARGETED_PLAYERS if rules else "opponents"
    return None


#: :func:`sacrificing_side`'s actor for a player the ability targets or picks
#: who can be you: "target player sacrifices", "any number of target players
#: each … sacrifice", the controller of a permanent the ability targeted.
TARGETED_PLAYERS = "targeted"


def _targeted_players(unit: AbilityUnit | None) -> str:
    """Who a spell's or activated ability's "that player" is: the players it
    targets. Only opponents when every player head it chooses is an opponent
    ("Any number of target opponents each sacrifice …" — Will of the Abzan),
    else :data:`TARGETED_PLAYERS` ("Any number of target players each lose 2
    life and sacrifice …" — Priest of Forgotten Gods)."""
    chosen = {
        filter_controller(getattr(c.node, "target", None), unit)
        for c in (unit.effects if unit is not None else ())
        if tag_of(c.node) == "TargetOnly"
    }
    return "opponents" if chosen == {"Opponent"} else TARGETED_PLAYERS


def sacrifice_actor_scope(unit: AbilityUnit, node: TypedMirrorNode) -> str | None:
    """WHO a ``Sacrifice`` effect forces to sacrifice (CR 701.21a: a player only
    sacrifices a permanent they control) — ``"opponents"``, ``"each"`` (every
    player, you included — Braids, Smokestack), or ``None`` (you: a you-sac outlet
    or a "you may sacrifice" choice — Mycoloth, Winter, Tormented Loner).

    The owning wrapper's ``player_scope`` decides first (:data:`_EDICT_ACTORS` —
    Grave Pact's wrapper says ``Opponent`` while its sacrificed filter is mislabeled
    ``controller: You``); otherwise the sacrificed filter's controller
    (:func:`_sac_actor_scope`). The one actor read ``edict_makers`` scopes by and
    the forced-only edict walk (``removal_tutors.removal_edict_answers``) gates on.
    """
    return _sacrifice_actor(unit, node, rules=False)


def sacrificing_side(unit: AbilityUnit | None, node: TypedMirrorNode) -> str:
    """Whose permanents a ``Sacrifice`` effect puts into a graveyard, by the
    rules alone (CR 701.21a: "A player can't sacrifice … a permanent they don't
    control"): ``"yours"``, ``"theirs"`` or ``"either"``. The same read as
    :func:`sacrifice_actor_scope` without the edict lanes' own calls: a target
    player can be you, and so can the controller of a permanent the ability
    targeted (Liliana of the Veil's piles) or the players it targets (Priest of
    Forgotten Gods); a friend-or-foe foe can be you ("You make this choice for
    yourself as well as each other player" — Virtus's Maneuver's ruling); "you
    and that player each sacrifice" is both of you; a sacrifice the player may
    decline (Braids, Arisen Nightmare's "each opponent may sacrifice") is still
    theirs; and the "that player" of a trigger watching an opponent is that
    opponent. With no ``unit`` (an ability a static grants), the sacrificed
    filter's controller alone. A "keep some, sacrifice the rest" is every
    player's, you among them, whoever chooses (Cataclysm; Tragic Arrogance)."""
    if tag_of(node) == "ChooseAndSacrificeRest":
        return "either"
    actor = (
        _sac_actor_scope(node, None, rules=True)
        if unit is None
        else _sacrifice_actor(unit, node, rules=True)
    )
    if actor == "opponents":
        return "theirs"
    return "yours" if actor is None else "either"


def sacrifice_actor(
    unit: AbilityUnit, node: TypedMirrorNode, *, rules: bool
) -> str | None:
    """:func:`sacrifice_actor_scope`'s read; ``rules`` makes it
    :func:`sacrificing_side`'s (``"opponents"``, ``"each"``,
    :data:`TARGETED_PLAYERS` or ``None``)."""
    # A sacrifice phase parks, recovered by the seam, is another player's when its
    # clause names them ("Each opponent who lost life this turn sacrifices a
    # creature …" — Papalymo Totolymo); any other reads as below.
    recovered = recovered_on(unit, node) if tag_of(node) == "Unimplemented" else None
    if recovered is not None and recovered.concept == "sacrifice":
        if done_by_another(recovered):
            return "opponents"
        # "each player sacrifices X creatures" (Gluttonous Hellkite's cast
        # trigger, parked whole as ``enters_with_clause``) — every player.
        if recovered.scope == "each" and IMPERATIVE not in recovered.reading:
            return "each"
    if not rules and _punisher_choice(unit, node):
        return None
    looped = _looped_object_controller(unit, node)
    if looped is not None:
        return looped
    if rules and effect_owner_voted_for(unit.node, node):
        return "each"
    owner = effect_owner_player_scope(getattr(unit, "node", None), node)
    if rules:
        offered = effect_offered_to(unit.node, node)
        if offered == ANY_PLAYER_SCOPE or owner == YOU_AND_OPPONENT_SCOPE:
            # any player may, you among them; you and that player both
            return "each"
        if offered is not None:
            return "opponents"  # "any opponent may sacrifice …"
    if owner in _EDICT_ACTORS:
        return _edict_scope(owner)
    if owner == "ControlsCount":
        # "each player who controls the most lands sacrifices two lands" (Tectonic
        # Hellion's ruling: "If everyone controls the same number of lands,
        # everyone sacrifices two lands") — you can be among them.
        return "each"
    return _sac_actor_scope(node, unit, rules=rules)


#: The old name, kept (:func:`sacrifice_actor`).
_sacrifice_actor = sacrifice_actor


def punisher_choice(unit: AbilityUnit, node: TypedMirrorNode) -> bool:
    """Whether a ``Sacrifice`` is the sacrificing player's choice with a
    penalty for declining (:func:`_punisher_choice`): a loss that player may
    decline."""
    return _punisher_choice(unit, node)


def _punisher_choice(unit: AbilityUnit, node: TypedMirrorNode) -> bool:
    """Whether a ``Sacrifice`` is the sacrificing player's choice with a
    penalty for declining — an optional sacrifice whose next step fires only
    when it was not performed: Braids, Arisen Nightmare's "each opponent may
    sacrifice a permanent … For each opponent who doesn't, that player loses
    2 life and you draw a card". The player picks the cheaper branch, so it
    forces nothing: no edict (Blood Rites, 2026-11-02). "You may have each
    opponent sacrifice" has no such branch and stays one."""
    for wrapper in iter_typed_nodes(getattr(unit, "node", None)):
        if getattr(wrapper, "effect", None) is not node:
            continue
        if getattr(wrapper, "optional", False) is not True:
            return False
        nxt = getattr(wrapper, "sub_ability", None)
        cond = getattr(nxt, "condition", None)
        return (
            tag_of(cond) == "Not"
            and tag_of(getattr(cond, "condition", None)) == "EffectOutcome"
            and getattr(getattr(cond, "condition", None), "signal", None)
            == "OptionalEffectPerformed"
        )
    return False


def _looped_object_controller(unit: AbilityUnit, node: TypedMirrorNode) -> str | None:
    """The actor of a ``Sacrifice`` of "it" an ability repeats over each object
    of a population — "For each creature, its controller sacrifices it unless
    they pay X life" (Killing Wave: ``repeat_for`` an ``ObjectCount`` of
    creatures, the sacrifice's ``ParentTarget`` the object in hand). Each
    object's controller sacrifices it (CR 701.21a: a player sacrifices only a
    permanent they control), so the population's controller is the actor: any
    player's → ``"each"``, an opponent's → ``"opponents"``; yours, or no such
    loop → ``None``."""
    if tag_of(getattr(node, "target", None)) != "ParentTarget":
        return None
    root = getattr(unit, "node", None)
    if getattr(root, "effect", None) is not node:
        return None
    repeat = getattr(root, "repeat_for", MISSING)
    qty = getattr(repeat, "qty", None) if isinstance(repeat, TypedMirrorNode) else None
    if tag_of(qty) != "ObjectCount":
        return None
    ctrl = filter_controller(getattr(qty, "filter", None))
    if ctrl is None or ctrl in ("All", "EachPlayer", "Each"):
        return "each"
    if ctrl in OPPONENT_ACTOR_TAGS:
        return "opponents"
    return None


def _sac_is_edict(unit: AbilityUnit, sac_node: TypedMirrorNode) -> bool:
    """Whether a ``Sacrifice`` EFFECT is an EDICT (someone ELSE sacrifices their own).

    Phase tags "each opponent / each other player sacrifices" edicts with a
    ``player_scope`` of ``Opponent`` / ``All`` on the ability WRAPPER that OWNS the
    sacrifice — a trigger's ``execute``, a sequential ``sub_ability``, or a modal
    ``mode_abilities`` arm (Baleful Beholder's "Each opponent sacrifices an
    enchantment") — while MISLABELING the sacrificed permanent's filter
    ``controller: You``. Per CR 701.21a a player can only sacrifice a permanent THEY
    control, so the effect is an EDICT, not a self-sac outlet. Reading the scope of
    the sacrifice's OWN wrapper (not a sibling's) rejects the edict (Grave Pact,
    Dictate of Erebos, Baleful Beholder's modal arm) while a genuine self-sac
    (Mycoloth's Devour — no non-controller scope on the sac's wrapper) still fires.
    """
    return effect_owner_player_scope(getattr(unit, "node", None), sac_node) in (
        _EDICT_ACTORS
    )


def _condition_leaves(cond: object) -> list[object]:
    """Flatten an And/Or/Not condition tree to its LEAF condition nodes
    (ADR-0038 W4 giant, deep descent). "If you control an artifact and an
    enchantment" (When We Were Young, Okiba Salvage, Banishing Slash) types
    as a single ``T_condition__And`` wrapping TWO ``QuantityCheck`` leaves
    (one per type), not one compound tag the flat ``tag_of`` switch in
    :func:`_artifacts_enchantments_matter` can read directly. CR 608.2b: a
    natural-language "and"/"or" join is structurally a conjunction/
    disjunction of independently-true-or-false checks, so unwrapping to the
    leaves is lossless — an Or's members are each still a standalone
    condition, the SAME shape a bare (non-compound) condition site already
    is. A ``Not``-wrapped leaf is kept (not dropped): mirrors legacy's
    ANY-comparator-direction philosophy (a "control NO artifacts" floor
    punisher still wants an artifacts deck).
    """
    tag = tag_of(cond)
    if tag in ("And", "Or"):
        out: list[object] = []
        for sub in getattr(cond, "conditions", ()) or ():
            out.extend(_condition_leaves(sub))
        return out
    if tag == "Not":
        inner = getattr(cond, "condition", None)
        return _condition_leaves(inner) if inner is not None else []
    return [cond]


def _is_generic_creature_filter(filt: object) -> bool:
    """A GENERIC "creatures you control" filter (CR 604.3) — Creature in core types,
    NO subtype, controller you, ON THE BATTLEFIELD (CR 110.1 default zone for
    "creature" absent an explicit zone qualifier — phase sometimes states
    ``InZone: Battlefield`` explicitly, e.g. a Counters-predicate filter's
    "with a +1/+1 counter on it" reading — CR 400.2, that's still the
    default population, NOT a zone restriction). A tribal (subtyped)
    filter is ``type_matters``, a different lane; a single-target
    removal/buff (controller any) fails the gate. ADR-0039 W7: an
    explicit NON-battlefield ``InZone`` predicate (Wire Surgeons' "each
    artifact creature card in your GRAVEYARD has encore" — a graveyard-
    recursion care, not a battlefield population) fails the gate —
    corpus-verified via the ADR-0039 W7 deep static-def descent, which
    reaches these buried graveyard-zone static defs a shallower walk
    never surfaced. A ``SharesQuality`` predicate (Haunted One's granted
    "... other creatures you control that SHARE A CREATURE TYPE with
    it" — a TRIBAL restriction phase encodes as a predicate, not a
    ``Subtype`` type_filters entry, so :func:`filter_subtypes` alone
    misses it) fails the gate too — CR 205.3 territory (``type_matters``),
    not a generic population.
    """
    zones = filter_inzone_zones(filt)
    return (
        filter_controller(filt) == "You"
        and "Creature" in filter_core_types(filt)
        and not filter_subtypes(filt)
        and "SharesQuality" not in filter_predicates(filt)
        and (not zones or set(zones) <= {"Battlefield"})
    )


# task #91 — the ParentTargetOwner beneficiary-scope helper (CR 108.3). Some
# lanes stamp a chain's whole-card DOER scope "you" even when the actual
# resource lands with the OWNER of an EARLIER-targeted permanent/card, not
# the caster: "The owner of target permanent shuffles it into their
# library, then reveals..., they put it onto the battlefield" (Chaos Warp),
# "...shuffles it into their library, then draws two cards" (Oblation),
# "...shuffles it into their library, then exiles the top card...they may
# cast it" (Audacious Swap), "...shuffles it into their library. Then that
# player discovers X" (Zoyowa's Justice), "search its owner's graveyard,
# hand, and library...That player shuffles, then draws" (Deadly Cover-Up).
# :func:`_root_target_filter` finds the chain's real, single-object CHOICE
# (never a mass/symmetric effect's filter, and never a back-reference tag)
# that ``ParentTarget``/``ParentTargetOwner`` resolve through;
# :func:`_target_owner_beneficiary_scope` maps its ownership constraint to a
# lane scope: 'opponents' when the filter itself names ``Owned: Opponent``
# (Deadly Cover-Up's "a card from an OPPONENT's graveyard" — the beneficiary
# is ALWAYS an opponent), else 'any' (Chaos Warp/Oblation/Audacious Swap/
# Zoyowa's Justice's unconstrained "target permanent"/"target nonland
# permanent"/"target artifact or creature" can be YOURS or an opponent's —
# the beneficiary follows whoever you chose to target).
#
# A unit with NO real root filter returns ``None`` — the caller keeps its
# default scope, since a SelfRef-anchored "its owner" names an object whose
# owner never varies with a target at all (Yes Man, Personal Securitron's
# stolen-creature-leaves-battlefield token grant; Oft-Nabbed Goat's own
# dies-trigger draw) — the object IS the analyzed card itself, whose owner
# is definitionally the deckbuilder ("you"), not a variable target's owner.
# Corpus-verified (2026-07, every commander-legal unit carrying a
# ParentTargetOwner recipient, 63 cards): the ONLY units with BOTH a
# ParentTargetOwner recipient AND a real root target filter are the five
# named cards above plus Path of Peace / Misfortune's Gain ("Destroy target
# creature. Its owner gains 4 life." — lifegain_makers, also fixed here) and
# Pharika / Funeral Pyre ("Exile target card from a graveyard. Its owner
# creates a token." — token_maker's OWN membership gate is scope-coupled
# [``concept.scope not in YOU_EACH``], so correcting its scope would DROP
# these two from the lane's membership; that membership+scope call was out
# of scope for #91 and deferred — FIXED together in task #93: ``_token_maker``
# now calls this SAME helper per-unit and admits a ``ParentTargetOwner``
# recipient whose beneficiary resolves "any", firing scope "any" instead of
# the hardcoded "you"). Every other
# hit is a "shuffle THIS card into its own owner's library" tuck-cycle
# (Beacon of Immortality, Blitz Hellion, Cerulean Sphinx, …) whose ONLY
# ParentTargetOwner-tagged effect is an ``Shuffle``/``other`` concept no
# lane reads for scope at all — genuinely no bug, nothing to fix.
# The walk and its skip set are the crosswalk's (``root_target_filter`` /
# ``TARGET_BACKREF_TAGS``), shared with ``crosswalk.token_creator_side``.
_TARGET_OWNER_BACKREF_TAGS = TARGET_BACKREF_TAGS
_root_target_filter = root_target_filter


def _target_owner_beneficiary_scope(unit: AbilityUnit) -> str | None:
    """'opponents' when the root target filter constrains ownership to an
    opponent (``Owned: Opponent``), 'any' when it names no owner constraint
    at all, ``None`` (no override — the caller keeps its default scope) when
    :func:`_root_target_filter` finds no real target."""
    filt = _root_target_filter(unit)
    if filt is None:
        return None
    return "opponents" if filter_owned_controller(filt) == "Opponent" else "any"


_RING_CONDITIONS: frozenset[str] = frozenset({"IsRingBearer"})
# Permission tags marking a cast/play-FROM-EXILE build-around (CR 116 / 702.170).
_CAST_FROM_EXILE_PERMS: frozenset[str] = frozenset({"PlayFromExile", "Plotted"})


def _whole_card_maker(
    tree: ConceptTree, concept: str, key: str, scope: str
) -> list[Signal]:
    """A whole-card presence maker (granularity c): the first ``concept`` effect →
    one ``Signal(key, scope)``. The shared shape for the batch-5 phase-native
    makers (discover / venture / amass / incubate / dice / facedown / day-night /
    phasing) — each a clean structural read off a first-class effect node.
    """
    for c in tree.effect_concepts(concept):
        return [Signal(key, scope, "", c.raw, tree.name, "high")]
    return []


# ── Batch 8 lanes (ADR-0035 Stage 2) ─────────────────────────────────────────

# Battlefield permanent types a single-target exile/removal subject may name
# (CR 115.1 / 406.1) — mirrors the deleted ``_signals_ir``'s identically-named type set.
_PERMANENT_TYPES: frozenset[str] = frozenset(
    {"Creature", "Permanent", "Artifact", "Enchantment", "Planeswalker", "Battle"}
)

# task #88 — a reveal/mill/dig producer concept. When ONE of these appears
# BEFORE a ``change_zone``(->Library)/``put_library_position`` concept in
# the SAME unit's ``effects`` chain, the put/change_zone's target filter
# describes a CARD among the just-revealed/milled population ("Put all Elf
# cards revealed this way into your hand and the rest on the bottom of
# your library" — Sylvan Messenger/Goblin Ringleader/Enlistment Officer's
# tribal-reveal cycle; "mill four cards, then you may put a creature or
# land card from among the milled cards on top" — Lluwen), never a
# targeted BATTLEFIELD permanent — even though the filter can carry a bare
# permanent core type (Creature/Land) or a creature-race SUBTYPE
# (Elf/Goblin/Merfolk/Zombie/Soldier/Kavu) that ``_perm_subject`` would
# otherwise treat as a permanent tell. The REVERSE order (a genuine tuck
# FOLLOWED BY a reveal — Chaos Warp's "shuffle it into their library, then
# reveals the top card…", Audacious Swap's "shuffles it into their
# library, then exiles the top card…", Proteus Staff's "Put target
# creature on the bottom of its owner's library. That creature's
# controller reveals cards…") is unaffected — those don't match this
# ordering, so the genuine tuck target is untouched. Corpus-verified
# false-positive class (task #88 sweep): Sylvan Messenger, Brass Herald,
# The Fourteenth Doctor, Tidal Courier, Goblin Ringleader, Enlistment
# Officer, Grave Defiler, Kavu Howler, Sages of the Anima (all `reveal_top`
# selection cycles), Lluwen Imperfect Naturalist (`mill`), Ajani
# Unyielding's +2 / Garruk Caller of Beasts' +1 / Enshrined Memories / Lair
# Delve (the SAME reveal-then-filter idiom on a DIFFERENT ability of a
# multi-mode card — the genuine removal on Ajani/Garruk comes from an
# UNRELATED ability, exile/battlefield-put respectively, not this one).
# A library SEARCH before the tuck is the same idiom (2026-10-31): Insatiable
# Avarice's "Search your library for a card, then shuffle and put that card on
# top" puts the found card on top, and the removal job read scored it as a
# soft tuck with no permanent type at all.
_TUCK_SELECTION_SIBLINGS: frozenset[str] = frozenset(
    {"mill", "dig", "reveal_top", "reveal_until", "exile_top", "tutor"}
)


def _tuck_preceded_by_selection(effects: Sequence[ConceptNode], idx: int) -> bool:
    """Whether a reveal/mill/dig producer (:data:`_TUCK_SELECTION_SIBLINGS`)
    appears BEFORE index ``idx`` in ``effects`` — the task #88 card-
    selection veto (see that constant's docstring)."""
    return any(e.concept in _TUCK_SELECTION_SIBLINGS for e in effects[:idx])


# Discard-owning wrapper actors that mark an OPPONENT-directed discard (CR
# 701.9): phase mislabels a modal/saga/per-opponent "each opponent discards"
# recipient ``Controller`` but hangs ``player_scope: Opponent`` on the wrapper
# (The Eldest Reborn ch. 2, Aclazotz). ``All``/``Each`` are deliberately
# ABSENT — a symmetric wheel (Dark Deal) hits YOU too and stays loot fuel.
_OPP_DISCARD_ACTORS: frozenset[str] = frozenset(
    {"Opponent", "Opponents", "EachOpponent", "TargetPlayer", "TargetOpponent"}
)


def _choose_opponent_bound_discard(unit: AbilityUnit) -> object | None:
    """The Discard/DiscardCard effect immediately bound to a unit-root
    ``Choose(choice_type='Opponent')`` (CR 601.2c — choosing a player as
    part of resolving a spell/ability), or ``None``. ``opponent_discard`` reads
    it as the opponent's discard, ``discard_outlet`` as not yours.

    Fervent Mastery: "If the {2}{R}{R} cost was paid, AN OPPONENT discards
    any number of cards, then draws that many cards." parses to a root
    ``Choose{choice_type: Opponent}`` immediately followed by a
    ``Discard{target: Controller}`` — the chosen opponent has no typed
    carrier of its own to re-read structurally (``Choose`` doesn't record
    WHERE its choice gets consumed), so POSITION is the only signal: the
    VERY NEXT effect in the chain, never a deeper sibling. Corpus-
    verified: Fervent Mastery is the ONLY commander-legal
    ``Choose(Opponent)``-root card with any discard concept at all in its
    unit, and its OWN second, unrelated "discard three cards at random"
    self-cost deep in the SAME chain (post-tutor, its own ``Controller``
    target genuinely means you) is excluded by the immediate-successor
    requirement — it is not this function's return value.
    """
    root = getattr(unit, "node", None)
    eff = getattr(root, "effect", None)
    if not chooses(eff, "Opponent"):
        return None
    sub = getattr(root, "sub_ability", None)
    return getattr(sub, "effect", None) if sub is not None else None


# Sibling-return target tags marking the SAME exiled object coming back (CR
# 603.6e) — the blink tell the exile_removal lane vetoes on.
_RETURN_TARGET_TAGS: frozenset[str] = frozenset(
    {"ParentTarget", "TrackedSet", "TrackedSetFiltered"}
)
# ExileTop owners naming ANOTHER player's library (a theft-impulse — Gonti,
# Night Minister exiles from the damaged OPPONENT's library): not the
# your-library impulse engine.
# Wrapper ``player_scope`` actors that make an ``ExileTop{player: Controller}`` an
# exile of THEIR library (CR 406.1), not yours.
_OPP_TOP_WRAPPER_SCOPES: frozenset[str] = frozenset(
    {"Opponent", "Opponents", "EachOpponent", "TargetOpponent", "TargetPlayer"}
)
_OPP_TOP_OWNERS: frozenset[str] = TARGETED_PLAYER_TAGS | {
    "ParentTargetController",
    "Opponent",
    "Opponents",
    "EachOpponent",
    "TriggeringPlayer",
    "ScopedPlayer",
}
# +1/+1 / -1/-1 counter kinds (upper) — the counter_manipulation discriminator
# vs charge/oil/loyalty/fade (split-lane #4, CR 122.1 / 122.6).
_PT_COUNTER_KINDS: frozenset[str] = frozenset({"P1P1", "M1M1"})
# Dynamic-P/T modification tags (a +X/+X anthem/pump whose X is computed) —
# the scaling_pump / count_anthem mod-site anchor. The ``Set*`` forms are
# characteristic-defining */* bodies (variable_pt), NOT a pump — excluded.
_DYNAMIC_PT_MODS: frozenset[str] = frozenset({"AddDynamicPower", "AddDynamicToughness"})


def _site_raw(sdef: object) -> str:
    """A static-def site's grounding clause (its ``description``, else "")."""
    desc = getattr(sdef, "description", None)
    return desc if isinstance(desc, str) else ""


# ── Batch 9 lanes (ADR-0035 Stage 2) ─────────────────────────────────────────

# Spell-cast keywords (CR 702 — flash 702.8, flashback 702.34, cascade
# 702.85, …): an ``AddKeyword`` grant of one of these is a grant to a SPELL /
# castable card, never a battlefield keyword anthem (team_boost_or_grant). Normalized
# lower/spaceless/hyphenless (phase spells ``JumpStart``).
_SPELL_GRANT_KEYWORDS: frozenset[str] = frozenset(
    {
        "flashback",
        "flash",
        "cascade",
        "storm",
        "replicate",
        "conspire",
        "jumpstart",
        "retrace",
        "convoke",
        "improvise",
        "delve",
        "demonstrate",
        "casualty",
        "rebound",
        "escape",
        "affinity",
        "buyback",
        "madness",
    }
)
# RevealHand static ``who`` values that reach an OPPONENT's hand (CR 402.3):
# Telepathy's ``Opponents``, Zur's Weirding's symmetric ``AllPlayers`` (it
# reveals their hands too). A ``Controller`` self-reveal (Enduring Renewal)
# is not disruption.
_REVEAL_WHO_OPP: frozenset[str] = frozenset({"Opponents", "AllPlayers"})


def _discard_watch_is_opponent(unit: AbilityUnit) -> bool:
    """Whether a discarded-family trigger watches an OPPONENT's discard.

    phase carries the watched discarder on ``valid_target`` (Archfiend of
    Ifnir — ``Controller``) or on ``valid_card``'s controller (Megrim —
    ``Typed controller=Opponent``); either naming the opponent routes the
    trigger to the punisher lane (checklist #5 — the recipient nodes, never
    the mislabeled trigger_scope).
    """
    return (
        trigger_scope(unit.node) == "opponents"
        or trigger_subject_scope(unit.node) == "opponents"
    )


# ADR-0038 W3 batch 4 — a phase-parser gap distinct from the mirror above: a
# GRANTED/DELAYED trigger def (a pump-attached ``CreateDelayedTrigger``, a
# Saga-granted watcher) whose ``mode`` phase leaves ``MirrorVariant(key=
# "Unknown")`` entirely (Fire Giant's Fury's "Whenever it deals combat
# damage to a player this turn, exile ..."; Kang Dynasty's "whenever any of
# those creatures deals combat damage to a player, draw a card" — both
# verified via direct node inspection: mode.key=="Unknown", damage_kind
# left the generic "Any", so :func:`damage_to_player_trigger_kind` bails on
# the event-tag check before it ever reaches the recipient). phase DOES
# keep the clause on that ONE node's own ``description`` field, so this is
# a per-node structural read (never a whole-card scan): CR 510.1b/c.
_UNKNOWN_MODE_COMBAT_DAMAGE_TO_PLAYER = re.compile(
    r"deals combat damage to (?:a player|target player|that player"
    r"|an opponent|each opponent|target opponent|one of your opponents"
    r"|a player or planeswalker|target player or planeswalker)\b",
    re.IGNORECASE,
)


def _unknown_mode_combat_damage_to_player(trig: object) -> bool:
    """Whether trigger DEFINITION ``trig`` is an Unknown-mode node whose OWN
    ``description`` field confirms the "deals combat damage to a player"
    shape phase couldn't classify structurally at all (see module note
    above). Read ONLY when :func:`damage_to_player_trigger_kind` already
    returned ``None`` for this exact node — never overrides a structural
    miss into a wrong kind, matching the existing whole-card mirrors'
    fallback-only contract in this module.
    """
    mode = getattr(trig, "mode", None)
    if not (isinstance(mode, MirrorVariant) and mode.key == "Unknown"):
        return False
    desc = getattr(trig, "description", "") or ""
    return _UNKNOWN_MODE_COMBAT_DAMAGE_TO_PLAYER.search(desc) is not None


# Trigger modes marking a tap/untap payoff (CR 701.26a): phase's ``Taps`` /
# ``TapsForMana`` (both "becomes tapped" family) + ``Untaps`` (Inspired).
_TAP_EVENTS: frozenset[str] = frozenset({"taps", "untaps", "tapsformana"})
# Self-return target tags for the self-blink return half (CR 611.2b): the
# delayed return names the exiled object as ParentTarget / TrackedSet
# (Aetherling) or SelfRef / TriggeringSource (granted-quote forms).
_SELF_BLINK_RETURN_TAGS: frozenset[str] = frozenset(
    {"ParentTarget", "TrackedSet", "SelfRef", "TriggeringSource"}
)

# (suspect_matters was ADR-0036/0037 folded to a bucket-B ``tree_synthesis``
# arm; see ``_arm_suspect_matters``. The suspect verb/state discriminators
# — CR 701.60a/701.60b — now live there. cant_block_grant was T9-finalize
# folded the same way; ``_PACIFY_SIBLING_MODES`` / ``_CANT_BLOCK_THEMEABLE``
# now live in ``tree_synthesis.py`` alongside ``has_structural_cant_block_
# grant``.)

# global_ability_grant QUOTED-grant modification tags (CR 113.3 / 613.1f).
_GRANT_ABILITY_MOD_TAGS: frozenset[str] = frozenset(
    {"GrantAbility", "GrantTrigger", "GrantStaticAbility"}
)


# The predefined tokens whose own payoff lane the manifest serves (CR 111.10a
# Treasure, 111.10b Food, 111.10f Clue, 111.10g Blood), keyed lower-case. A card
# that cares about one of these tokens is that lane's payoff, so the tuner pairs
# it with the deck's ``<x>_makers`` and not with every token maker.
TOKEN_SUBTYPE_PAYOFF_KEYS: dict[str, str] = {
    "treasure": "treasure_matters",
    "food": "food_matters",
    "clue": "clue_matters",
    "blood": "blood_matters",
}


def is_unserved_artifact_kind(word: str) -> bool:
    """Whether a type word names artifacts broadly enough to be an
    ``artifacts_matter`` payoff: the Artifact card type, or an artifact type
    (CR 205.3g) with no payoff lane of its own (Powerstone, Map, Junk — phase
    carries a predefined token's subtype with an empty card-type list). A
    Treasure / Clue / Food / Blood word is that token's own payoff
    (:data:`TOKEN_SUBTYPE_PAYOFF_KEYS`): "whenever you sacrifice a Clue" cares
    about Clues, not about the deck's artifacts."""
    low = word.lower()
    return low == "artifact" or (
        low in ARTIFACT_TOKEN_SUBTYPES and low not in TOKEN_SUBTYPE_PAYOFF_KEYS
    )


def typed_token_payoff_signals(
    subtypes: Sequence[str], core_types: Sequence[str], raw: str, name: str
) -> list[Signal]:
    """The payoff signal(s) for a card that cares about tokens of the kind its
    filter names (a token replacement, a token-watching trigger, a token anthem),
    one per distinct ``(key, subject)``.

    Each named subtype carries its own subject: a predefined token with a served
    payoff lane fires that lane (Xorn's Treasure -> ``treasure_matters``); any other
    artifact type (:func:`is_unserved_artifact_kind` — Map, Powerstone, or a filter
    of "artifact tokens") fires ``artifacts_matter``; a creature type fires
    ``tokens_matter`` with the type as its subject, spelled as ``token_maker``
    spells it (Fisher's Talent's Fish -> ``tokens_matter|you|Fish``). A filter
    naming no subtype keeps the bare ``tokens_matter``, which cares about every
    token maker, unless its only core type is Artifact (Stridehangar Automaton's
    "artifact tokens"). Scope "you".
    """
    idents: list[tuple[str, str]] = []
    for st in subtypes:
        if st.lower() in TOKEN_SUBTYPE_PAYOFF_KEYS:
            idents.append((TOKEN_SUBTYPE_PAYOFF_KEYS[st.lower()], ""))
        elif is_unserved_artifact_kind(st):
            idents.append(("artifacts_matter", ""))
        else:
            idents.append(("tokens_matter", st))
    if not subtypes:
        if "Artifact" in core_types and "Creature" not in core_types:
            idents.append(("artifacts_matter", ""))
        else:
            idents.append(("tokens_matter", ""))
    return [
        Signal(key, "you", subject, raw, name, "high")
        for key, subject in dict.fromkeys(idents)
    ]


def recovered_card_recursion(c: ConceptNode, card_types: Iterable[str]) -> bool:
    """A recovered reanimation / recall residue (phase v0.104.0 fails closed on
    one it can't fully parse; tokens ``reanimate`` / ``graveyard_return``) of a
    card of one of ``card_types`` picked out of a graveyard — a target, or one
    from your own — that is not the card itself (its own return is
    self-recursion) and not only an opponent's (graveyard hate, the typed
    arm's ``Opponent`` controller gate). A reanimation needs no target: one
    you perform (``IMPERATIVE`` — "return a creature card put into a graveyard
    this way to the battlefield under your control", Necromantic Selection) or
    each player performs on their own graveyard (scope ``each`` — Patriarch's
    Bidding) puts the card onto the battlefield under its performer's control
    (CR 110.2a), as the typed arm reads a ``ChangeZone`` to the battlefield."""
    subject = c.subject
    performed = c.recovered_by == "reanimate" and (
        IMPERATIVE in subject or c.scope == "each"
    )
    return (
        c.recovered_by in ("reanimate", "graveyard_return")
        and any(t in subject for t in card_types)
        and CARD in subject
        and "Graveyard" in c.zones
        and (TARGETED in subject or YOURS in subject or performed)
        and SELF not in subject
        and THEIRS not in subject
        and c.scope != "opponents"
    )
