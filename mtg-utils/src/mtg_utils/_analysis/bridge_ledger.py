"""Ledgered bridges (ADR-0039) — the sanctioned straggler-serving mechanism.

A **ledgered bridge** is a gap-gated, corpus-bounded, self-retiring text read
that serves a signal lane where the typed substrate genuinely cannot yet: a
grammar straggler, a dropped clause, a missing face, or an upstream parse
failure. Bridges exist so the legacy-IR deletion (ADR-0039 / task #80) never
drops a legacy-served member — each bridge keeps its laggard cards served
until the post-deletion grammar sprint (task #82) or a phase bump lands the
real structure.

Every bridge is REGISTERED here, never written inline in a lane — and since
ADR-0048 the row also OWNS its emission (``key`` + ``scope``): the one
``bridge_signals`` lane fires every row, so no lane names a bridge id and
retiring a bridge is deleting its row (``tests/mtg-utils/test_bridge_ledger.py``
forbids a bridge id literal anywhere under ``lanes/``). A row carries:

* ``gap`` — the machine-checkable evidence the typed substrate still lacks
  the structure. This is what makes a bridge SELF-RETIRING: when a grammar
  verb / phase bump lands the structure, ``gap`` goes False, the bridge stops
  firing, and the convergence test flags the row for deletion.
* ``match`` — the bounded text/idiom read. ``census`` records the authored
  blast radius (how many corpus cards the pattern hits, at which phase tag),
  so a reviewer can see the bridge is a scalpel, not a regex lane.
* ``todo`` — the NAMED grammar TODO or upstream report that retires it. A
  bridge with no retirement path is a regex detector wearing a costume; the
  ledger forbids it by construction.

A bridge FIRES only when ``gap AND match`` — the gate guarantees a bridge
can never shadow (or fight) a real structural read of the same card.

**The convergence hook** is ``tests/mtg-utils/test_bridge_ledger.py``: for
every row and every pinned fixture card it asserts ``gap`` still holds (a
False ``gap`` fails RETIRE-READY: delete the row + its lane call, rewrite the
mechanism pin structural, keep the membership pin — the graduation rule) and
``match`` still hits (pattern rot fails loudly). Laggards stay visible at
every fixture regen; nothing retires silently.

Bridges restore prior serving — the serving the legacy IR gave (the
ADR-0039 deletion's laggards) or the serving an upstream phase regression
took away (a bump's parse failure, bridged until the next bump restores it).
With the legacy IR gone, a ``dropped_clause`` row may also serve a clause phase
drops whole that no path ever served (Decimator Beetle's -1/-1 counter, Heir of
the Ancient Fang's modified condition), each bounded by its census. Beyond that,
breadth is the typed substrate's job. A row emits one key: a dropped clause that
belongs to two lanes reaches only the row's (Zealous Persecution's one-sided
-1/-1 sweep is ``debuff_makers``, never ``mass_removal``) — that is the row's
limit, not a second row to add. A bridge that "could also" open a sibling lane
records that as a note for the grammar sprint instead of widening its own read.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, replace
from functools import cache
from typing import TYPE_CHECKING

from mtg_utils._analysis import signal_keys
from mtg_utils._analysis._subtypes import LAND_SUBTYPES
from mtg_utils._analysis._sweep_detectors import NAMED_PERMANENT_REGEX
from mtg_utils._analysis.signal_base import Signal
from mtg_utils._card_ir.crosswalk import (
    DAMAGE_EFFECT_TAGS,
    FACE_DOWN_PUT_TAGS,
    TEAM_BOOST_OR_GRANT_GRANT_KW,
    _filter_type_words,
    aggregate_filter,
    chosen_type_payoffs,
    counter_kind,
    damage_recipient,
    effect_filter,
    effect_owner_player_scope,
    effect_reaches_player,
    filter_controller,
    filter_core_types,
    filter_inzone_zones,
    filter_predicates,
    filter_subtypes,
    graveyard_recursion,
    is_power_damage,
    keyword_bodies,
    list_field,
    made_keyword_bodies,
    mana_restrictions,
    mana_spell_type_restriction,
    mod_keyword_name,
    named_permanent_refs,
    normalised_keyword,
    normalised_keyword_name,
    protective_keyword,
    pt_mod_signs,
    pump_is_negative,
    references_modified,
    replacement_event_tag,
    residue_is,
    root_target_filter,
    sacrifice_names_no_player,
    settap_state,
    subtype_refs,
    tag_of,
    trigger_turn_constraint,
    unit_keyword_grants,
)
from mtg_utils._card_ir.crosswalk.reads import (
    chosen_by_each_player_of_their_own,
    spares_tracked_set,
)

if TYPE_CHECKING:  # pragma: no cover
    from mtg_utils._card_ir.crosswalk import AbilityUnit, ConceptTree


# The four residue classes a bridge may serve (mtg-utils/CONTEXT.md):
# a grammar straggler (our clause grammar's frontier), a dropped clause
# (phase emits nothing for the clause), a missing face (W2c text-only tree),
# an upstream parse failure (phase tried and failed — the line preserved in an
# ``Unimplemented`` residue or in a hollow static def's ``description``, or
# emitted as a WRONG typed node: a misparse). ``test_bridge_ledger`` checks
# each row's kind against its pins' evidence where the kind is checkable.
BRIDGE_KINDS = frozenset(
    {
        "grammar_straggler",
        "dropped_clause",
        "missing_face",
        "upstream_parse_failure",
    }
)


@dataclass(frozen=True)
class Bridge:
    """One ledger row. See the module docstring for the field contracts."""

    bridge_id: str
    key: str  # the signal key served (legacy parity, one key per row)
    kind: str  # one of BRIDGE_KINDS
    todo: str  # the named grammar TODO / upstream report that retires this
    census: str  # authored blast radius: hits + corpus + phase tag + date
    pins: tuple[str, ...]  # representative fixture card names
    gap: Callable[[ConceptTree], bool]  # substrate still lacks the structure
    match: Callable[[ConceptTree], bool]  # the bounded text/idiom read
    # The emission the row serves (ADR-0048): the ledger — not a lane — emits
    # ``Signal(key, scope, "", text, card, "high")`` when the bridge fires, so a
    # bridge is ONE row and retiring it is deleting that row.
    scope: str = "you"  # "you" | "opponents" | "each" | "any"
    quote_oracle: bool = False  # carry the card's oracle text as Signal.text
    subject: str = ""  # the Signal subject, for a key that carries one

    def fires(self, tree: ConceptTree) -> bool:
        """Gap-gated firing — a landed structural read stands the bridge down.
        The match is asked first: it is mostly one oracle search, and it misses
        on nearly every card, so the gap's tree reads run only for the few it
        hits."""
        return self.match(tree) and self.gap(tree)

    def signal(self, tree: ConceptTree) -> Signal:
        """The signal this row serves for ``tree`` (call only when it fires)."""
        text = (tree.oracle or "") if self.quote_oracle else ""
        return Signal(self.key, self.scope, self.subject, text, tree.name, "high")


def _static_parse_failure_descs(tree: ConceptTree) -> Iterator[str]:
    """Descriptions of phase's ``static_structure`` parse-failure residues.

    Phase's static parser, on a line it recognizes but cannot structure,
    parks the WHOLE line as ``Unimplemented(name='static_structure')`` with a
    "Static pattern matched but line failed static parser: <line>" diagnostic
    (116 nodes corpus-wide at v0.20.0). The line text survives only there, so
    an upstream_parse_failure bridge both gap-checks and reads that node.
    """
    return tree.residues("static_structure")


def _says(rx: re.Pattern[str], texts: Iterable[str]) -> bool:
    """Whether any of ``texts`` — the residue / hollow-static descriptions a
    presence read returned — says ``rx``. The shape every text bridge's gap and
    match share: the gap asks it of the residue carrying the row's own clause,
    the match of the text that residue preserves."""
    return any(rx.search(t) for t in texts)


def _selfref_def_says(tree: ConceptTree, rx: re.Pattern[str]) -> bool:
    """Whether a static def scoped to the card itself (``SelfRef``) carries a
    keyword grant (``AddKeyword``) and says ``rx`` in its own description: phase
    folding a team grant into the card's own pump def (Moku, Meandering
    Drummer's "gets +2/+1 and creatures you control gain haste"), the grant text
    surviving on the mis-scoped def. A grant inside a quoted trigger the card
    gives itself is a ``GrantTrigger``, scoped right (Teroh's Vanguard)."""
    return any(
        tag_of(getattr(sdef, "affected", None)) == "SelfRef"
        and any(
            tag_of(m) == "AddKeyword" for m in getattr(sdef, "modifications", ()) or ()
        )
        and rx.search(getattr(sdef, "description", "") or "")
        for unit in tree.iter_units()
        for sdef in unit.static_defs()
    )


# ── Withercrown → lifeloss_makers ────────────────────────────────────────────
# "Enchanted creature has base power 0 and has 'At the beginning of your
# upkeep, you lose 1 life unless you sacrifice this creature.'" — phase's
# trigger parser recognizes the GRANTED trigger shape but fails the "unless"
# clause it wraps, parking the WHOLE granted-trigger body as
# ``Unimplemented(name='Unsupported unless clause')`` nested under the
# GrantTrigger modification's own ``trigger.execute.effect`` — OUTSIDE
# ``apply_unimplemented_recovery``'s ``unit.effects``-only scan (CR
# 119.3/119.4). Corpus-verified narrow: 8 of 65 "Unsupported unless clause"
# residues corpus-wide mention life loss at all, and of those the OTHER 3
# distinct cards (Archfiend of Spite, Court of Ambition, Remorseless
# Punishment) are third-person OPPONENT-directed punishers ("target opponent
# loses N life unless ...") — a DIFFERENT scope shape this bridge's
# self-scoped anchor ("^you lose") deliberately excludes (legacy parity; see
# the module docstring's "beyond-legacy breadth" note — NOT fired here, left
# for the grammar sprint).
_WITHERCROWN_RX = re.compile(r"^you lose \d+ life unless\b", re.IGNORECASE)


def _unless_clause_failure_descs(tree: ConceptTree) -> Iterator[str]:
    return tree.residues("Unsupported unless clause")


def _withercrown_gap(tree: ConceptTree) -> bool:
    # Keyed on the residue carrying THIS clause (CONTEXT.md "Gap predicate"), so a
    # phase fix to it reads RETIRE-READY even if another unless-clause stays parked.
    return _says(_WITHERCROWN_RX, _unless_clause_failure_descs(tree))


def _withercrown_match(tree: ConceptTree) -> bool:
    return _says(_WITHERCROWN_RX, _unless_clause_failure_descs(tree))


# ── Night Shift of the Living Dead → lifeloss_makers ─────────────────────────
# "After you roll a die, you may pay 1 life. If you do, increase or decrease
# the result by 1." — phase's clause grammar recognizes the die-roll trigger
# shape but fails the optional "you may pay 1 life. If you do, ..." rider,
# parking the WHOLE top-level ability effect as
# ``Unimplemented(name='unknown')`` (role=effect — WITHIN
# ``apply_unimplemented_recovery``'s scan scope, but the grammar's token
# table has no entry for this specific idiom yet; ADR-0039 forbids adding
# one this session). Anchored to the die-roll framing specifically so this
# bridge does NOT also fire for Yavimaya Bloomsage // Channel's structurally
# similar but CR-118.8-excluded "any time you could activate a mana ability,
# you may pay 1 life" mana-ability rider (a genuine painland shape, already
# excluded via the ramp effect sitting alongside it in the same unit).
_NIGHT_SHIFT_RX = re.compile(
    r"after you roll a die[^.]*\bpay\s+\d+\s+life\b", re.IGNORECASE
)


def _night_shift_gap(tree: ConceptTree) -> bool:
    # The residue carrying THIS clause, over the ``residues`` presence read.
    return _says(_NIGHT_SHIFT_RX, tree.residues())


def _night_shift_match(tree: ConceptTree) -> bool:
    return _says(_NIGHT_SHIFT_RX, tree.effect_residues())


# ── Zuko, Conflicted → lifeloss_makers ───────────────────────────────────────
# "At the beginning of your first main phase, choose one that hasn't been
# chosen and you lose 2 life — [4 modes]." The life loss is UNCONDITIONAL
# across every mode (CR 700.2 — a modal ability's shared cost/effect
# outside the mode list), but phase's modal parser drops it WHOLESALE: the
# trigger's own ``execute.effect`` is a bare ``GenericEffect`` placeholder
# (no LoseLife, no PayLife — not even an Unimplemented residue) and NONE of
# the 4 ``mode_abilities`` carry it either. ZERO trace, same absence-proof
# gap shape as the Degavolver/Anavolver and Warp/Blitz/Morph bridges above.
_ZUKO_RX = re.compile(r"choose one[^.]*\band you lose \d+ life\b", re.IGNORECASE)


def _zuko_gap(tree: ConceptTree) -> bool:
    return all(tag_of(n) not in ("PayLife", "LoseLife") for n in tree.iter_typed())


def _zuko_match(tree: ConceptTree) -> bool:
    return bool(_ZUKO_RX.search(tree.oracle))


# ── Warp / Blitz / Morph life-cost cycle → lifeloss_makers ──────────────────
# "Warp—{B}, Pay 2 life." (Timeline Culler), "Morph—Pay 5 life." (Zombie
# Cutthroat); phase v0.104.0 parses Tenacious Underdog's "Blitz—{2}{B}{B}, Pay 2
# life." as a ``Composite`` keyword cost, so blitz left this row. Unlike
# Flashback (a full ``Composite``/``PayLife`` structure rides
# ``root.keywords``, see :func:`_keyword_cost_concepts`), phase
# v0.20.0 drops these three newer alternative-casting keywords WHOLESALE —
# ``root.keywords`` doesn't even carry a bare variant entry for them, let
# alone a cost payload (CR 702.1/601.2f: an alternative way to cast the
# card, phase's keyword grammar frontier). ZERO trace anywhere in the tree.
# The keyword itself is recovered where the tree is built
# (``crosswalk.core._dropped_keyword_costs``, guarded by
# ``test_dropped_keyword_costs_canary``); this row reads those recovered rows for
# a life payment, keeping its prior keyword families (madness is not one).
_KEYWORD_DROPPED_KINDS = frozenset(
    {"warp", "blitz", "morph (face up)", "megamorph (face up)", "ninjutsu"}
)
_PAY_LIFE_RX = re.compile(r"\bpay \d+ life\b", re.IGNORECASE)


def _keyword_dropped_gap(tree: ConceptTree) -> bool:
    # No PayLife node anywhere, and phase parked the keyword line ("Warp—{B}, Pay 2
    # life.") as a residue.
    return all(
        tag_of(n) not in ("PayLife", "GrantAbility") for n in tree.iter_typed()
    ) and _says(_PAY_LIFE_RX, tree.residues())


def _keyword_dropped_match(tree: ConceptTree) -> bool:
    return any(
        alt.kind in _KEYWORD_DROPPED_KINDS and _PAY_LIFE_RX.search(alt.cost)
        for alt in tree.card_alt_costs
    )


# ── sacrifice_outlets: the label's two gaps (ADR-0070) ─────────────────────
# The key is the sacrifice-outlet label over the derived links
# (``links.labels.makes_you_sacrifice``). Two cards the label cannot read keep
# their serving here, each until phase types what is missing. CR 701.21a.
_REMINDER_RX = re.compile(r"\([^)]*\)")


def _untyped_sacrifice(concept: object) -> bool:
    """A ``sacrifice`` concept whose sacrificed filter phase typed with no type
    and no property: the subject is dropped."""
    target = getattr(getattr(concept, "node", None), "target", None)
    return (
        tag_of(target) == "Typed"
        and not filter_core_types(target)
        and not filter_subtypes(target)
        and not filter_predicates(target)
    )


def _untyped_sacrifice_gap(tree: ConceptTree) -> bool:
    """A sacrifice phase typed with an empty filter ("you may sacrifice one or
    more creatures" — Plumb the Forbidden): goes False once phase types the
    subject, and the label reads the card from then on."""
    return any(
        c.concept == "sacrifice" and _untyped_sacrifice(c) for c in tree.iter_concepts()
    )


#: Plumb the Forbidden's additional cost (CR 601.2f: the total cost includes
#: "sacrificing permanents").
_SACRIFICE_CREATURES_COST_RX = re.compile(
    r"\bas an additional cost to cast this spell, you may sacrifice one or more "
    r"creatures\b",
    re.IGNORECASE,
)


def _missing_face_gap(tree: ConceptTree) -> bool:
    """A face phase has no record of (the text-only tree): goes False once
    phase covers the face, and the label reads it from then on."""
    return tree.is_text_only


#: The additional cost of an Aftermath half phase has no record of (Start //
#: Finish's "As an additional cost to cast this spell, sacrifice a creature.").
_SACRIFICE_A_CREATURE_COST_RX = re.compile(
    r"\bas an additional cost to cast this spell, sacrifice an? creature\b",
    re.IGNORECASE,
)


# ── cheat_into_play residual class (ADR-0039 W7 endgame) ────────────────────
# Three bridges close the LAST 20 of the key's residual live_only set (40 at
# session start; 3 closed structurally — Dr. Eggman/Impromptu Raid's scan-
# scope descent, Telemin Performance's reveal_until-sibling origin trust,
# all in crosswalk_signals.py; 17 adjudicated as sheds — legacy over-fires
# a land-only-restricted put [CR 305.1: playing a land is a special action,
# never a cast — the SAME carve-out already excludes Boreas Charger et al.]
# or a name-match-only / bare-'Card' filter that carries ZERO type
# restriction [CR 201.1 names a card's name as its own characteristic,
# distinct from CR 205.1's type line — never guess a Land could be
# excluded by trusting a filter that can't tell]). CR 601.2 (casting
# defined) / CR 110.4a (permanent card) throughout for the "put onto the
# battlefield WITHOUT casting" idiom itself.
#
# (2) A DROPPED clause with the type/count evidence specifically degraded —
# CONTEXT.md's third residue class: the tree HAS nodes, just degraded (an
# emptied ``SearchLibrary``/``Dig``/``RevealUntil`` filter — Curse of
# Misfortunes' "for a Curse card" self-reference drops to ``type_filters:
# []``, Empty the Laboratory's "equal to the number of Zombies sacrificed"
# dynamic count drops to a bare ``Fixed(1)``/``Any()`` filter; a swallowed
# CONDITION with zero residue at all — Matter Reshaper's "if it's a
# permanent card with mana value 3 or less" and Eladamri's "if you reveal a
# creature card this way" both vanish with no Unimplemented node, no
# condition field, nothing; or the reveal/selection MECHANISM itself never
# becomes a node — Turntimber Symbiosis's "look at the top seven cards...
# put a creature card...onto the battlefield" survives only as the
# CONSEQUENCE replacement [+1/+1 counters if mv<=3], Game Preserve's
# symmetric "if all cards revealed are creature cards, put them onto the
# battlefield" has NO node past the bare ``RevealTop``, Wakanda Forever!'s
# ``Dig`` collapses the "onto the battlefield WITH a counter" OR "into your
# hand" modal choice to a single ``destination: Hand``, and Green Sun's
# Twilight's X-gated modal destination swallows into an Unimplemented
# 'choose' with the ACTUAL destination logic nowhere reachable). Gap is an
# ABSENCE proof over the SAME core/subtype helpers the structural arms use
# — self-retiring the moment any of these nodes' filter/count/destination
# lands real evidence (the structural arm fires on its own, no edit here).
def _cheat_no_battlefield_type_evidence(tree: ConceptTree) -> bool:
    for n in tree.iter_typed():
        tg = tag_of(n)
        if tg in ("ChangeZone", "ChangeZoneAll"):
            if getattr(n, "destination", None) != "Battlefield":
                continue
            filt = effect_filter(n)
            cores = set(filter_core_types(filt))
            if cores and not cores <= {"Land"}:
                return False
            if not cores:
                subs = {s.lower() for s in filter_subtypes(filt)}
                if subs and not subs & LAND_SUBTYPES:
                    return False
        elif tg in ("RevealUntil", "Dig"):
            # a Dig puts onto its ``destination`` (Turntimber Symbiosis's "put a
            # creature card from among them onto the battlefield", typed since
            # phase v0.118.0)
            field = "kept_destination" if tg == "RevealUntil" else "destination"
            if getattr(n, field, None) != "Battlefield":
                continue
            filt = effect_filter(n)
            cores = set(filter_core_types(filt))
            if cores and not cores <= {"Land"}:
                return False
            if not cores:
                subs = {s.lower() for s in filter_subtypes(filt)}
                if subs and not subs & LAND_SUBTYPES:
                    return False
    return True


_CHEAT_DROPPED_CLAUSE_RX = re.compile(
    r"(?:"
    r"you may put that card onto the battlefield if it's a permanent card "
    r"with mana value \d+ or less|"
    r"if you reveal a creature card this way, put it onto the battlefield|"
    r"put those cards onto the battlefield and the rest on the bottom of "
    r"your library|"
    r"put a creature card from among them onto the battlefield\. if that "
    r"card has mana value|"
    r"put a permanent card from among them onto the battlefield with an "
    r"indestructible counter|"
    r"if all cards revealed this way are creature cards, put those cards "
    r"onto the battlefield|"
    r"if x is 5 or more, instead put the chosen cards onto the battlefield"
    r")",
    re.IGNORECASE,
)


def _cheat_dropped_clause_match(tree: ConceptTree) -> bool:
    return bool(tree.oracle and _CHEAT_DROPPED_CLAUSE_RX.search(tree.oracle))


# (3) A ``RevealUntil`` whose ``kept_destination`` reads 'Hand' even though
# the card text puts the revealed card onto the BATTLEFIELD — an upstream
# mis-parse (the revealer and the putter are DIFFERENT actors: "its
# controller reveals... puts that card onto the battlefield" — Chaos
# Mutation, Chaotic Transformation). No typed Battlefield destination
# survives anywhere for this clause; :func:`_cheat_no_battlefield_type_
# evidence` is the shared gap.
_CHEAT_KEPT_DEST_MISPARSE_RX = re.compile(
    r"(?:"
    r"its controller reveals cards from the top of their library until "
    r"they reveal a creature card, puts that card onto the battlefield|"
    r"its controller reveals cards from the top of their library until "
    r"they reveal a card that shares a card type with it, puts that card "
    r"onto the battlefield"
    r")",
    re.IGNORECASE,
)


def _cheat_kept_dest_misparse_match(tree: ConceptTree) -> bool:
    return bool(tree.oracle and _CHEAT_KEPT_DEST_MISPARSE_RX.search(tree.oracle))


# (5) Ao, the Dawn Sky's own MODAL parser diagnostic, named exactly
# ``modal_mode_unsupported_qualifier`` (phase's modal grammar can't
# structure a "total mana value N or less" qualifier on a "put any number
# of nonland permanent cards... onto the battlefield" mode) — anchored to
# that literal diagnostic name, corpus-verified sole hit.
def _cheat_modal_unsupported_gap(tree: ConceptTree) -> bool:
    return any(
        True
        for n in tree.iter_typed()
        if tag_of(n) == "Unimplemented"
        and getattr(n, "name", None) == "modal_mode_unsupported_qualifier"
    )


def _cheat_modal_unsupported_match(tree: ConceptTree) -> bool:
    for n in tree.iter_typed():
        if tag_of(n) != "Unimplemented":
            continue
        if getattr(n, "name", None) != "modal_mode_unsupported_qualifier":
            continue
        desc = (getattr(n, "description", "") or "").lower()
        if "onto the battlefield" in desc:
            return True
    return False


# ── direct_damage — shared gap for the whole dropped-clause/upstream-parse-
# failure residual (ADR-0039 W7 endgame) ─────────────────────────────────────
# No ``DealDamage``/``DamageAll``/``DamageEachPlayer`` node ANYWHERE in the
# tree structurally reaches a player (the lane's own ``effect_reaches_player``
# / ``has_nested_damage_reaching_player`` checks both already missed, or the
# tree carries no such node at all — including a phase-missing face with ZERO
# units, Insult // Injury's Aftermath back half). Self-retiring PER CARD: the
# day phase decomposes any one idiom below into a typed damage node whose
# recipient resolves, this shared gap goes False for THAT card specifically
# (``effect_reaches_player`` finds it and returns early) while staying True
# for every other card still missing its own structure: a shared broad gap
# with a narrow match per bridge.
def _no_player_reaching_damage_node(tree: ConceptTree) -> bool:
    for unit in tree.iter_units():
        for n in unit.iter_typed():
            if tag_of(n) in DAMAGE_EFFECT_TAGS and effect_reaches_player(n, unit.node):
                return False
    return True


# (2) Vexing Arcanix's "... they put it into their graveyard and ~ deals 2
# damage to them" — the trailing damage clause is dropped after an
# ``Unimplemented(name='otherwise')`` residue; a SEPARATE upstream bug also
# misreads the earlier ``RevealTop.player`` as ``Controller()`` instead of
# the activated ability's OWN targeted player (out of THIS bridge's scope —
# the damage recipient text alone is what direct_damage needs).
_VEXING_ARCANIX_RX = re.compile(
    r"put(?:s)? it into their graveyard and [^.]*deals? \d+ damage to them",
    re.IGNORECASE,
)


def _vexing_arcanix_match(tree: ConceptTree) -> bool:
    return bool(_VEXING_ARCANIX_RX.search(tree.oracle or ""))


# (3) Curse of Shaken Faith's "Enchant player" + "... this Aura deals 2
# damage to them" (CR 303.4c) — the Aura's OWN enchant-target TYPE (player,
# vs. creature/permanent) lives nowhere in the tree: ``AttachedTo`` is a bare
# zero-field marker tag shared by every enchant-restriction, so the sibling
# ``ParentTarget`` damage recipient can never structurally resolve. Corpus-
# verified: of 42 commander-legal "Enchant player" Auras, only this one both
# matches the idiom AND still lacks a typed reach (Curse of the Pierced
# Heart's structurally-identical-looking "that player" is ALREADY a typed
# ``Or[TriggeringPlayer, Typed[Planeswalker]]`` target, not a bare
# ``ParentTarget`` — genuinely different phase output, no bridge needed).
_CURSE_SHAKEN_FAITH_RX = re.compile(
    r"^enchant player\b.*\bdeals? \d+ damage to (?:them|that player)\b",
    re.IGNORECASE | re.DOTALL,
)


def _curse_shaken_faith_match(tree: ConceptTree) -> bool:
    return bool(_CURSE_SHAKEN_FAITH_RX.search(tree.oracle or ""))


# (4) Flames of the Blood Hand's HEADLINE sentence — "~ deals 4 damage to
# target player or planeswalker." — is dropped WHOLESALE; the only surviving
# unit is the THIRD sentence's "gains no life instead" replacement effect
# (an ``Unimplemented`` under an ``S_replacements`` wrapper). Unlike the
# trailing-clause idioms below, the missing clause here is the FIRST
# sentence, not a tail.
_FLAMES_BLOOD_HAND_RX = re.compile(
    r"deals \d+ damage to target player or planeswalker\. the damage "
    r"can't be prevented",
    re.IGNORECASE,
)


def _flames_blood_hand_match(tree: ConceptTree) -> bool:
    return bool(_FLAMES_BLOOD_HAND_RX.search(tree.oracle or ""))


# (7) Insult // Injury's Aftermath back face ("Injury deals 2 damage to
# target creature and 2 damage to target player or planeswalker") gets ZERO
# units in its ``ConceptTree`` — neither phase's own parse nor the W2c
# text-only fallback structures this face at all (the shared gap trivially
# holds: an empty ``tree.units`` loop never finds a reaching node).
_INSULT_INJURY_RX = re.compile(
    r"injury deals \d+ damage to target creature and \d+ damage to "
    r"target player or planeswalker",
    re.IGNORECASE,
)


def _insult_injury_match(tree: ConceptTree) -> bool:
    return bool(_INSULT_INJURY_RX.search(tree.oracle or ""))


# (9) Captain Rex Nebula's granted "Crash Land" trigger — "Whenever ~ deals
# damage, roll a six-sided die. If the result is equal to ~'s mana value,
# sacrifice ~, then it deals that much damage to any target." — decomposes
# into a REAL typed chain (``Unimplemented('crash')`` -> ``RollDie`` ->
# ``Sacrifice``) but the chain's OWN ``sub_ability`` terminates at
# ``Sacrifice`` (``sub_ability=None``); the FINAL "it deals that much damage"
# step carries no node.
_CAPTAIN_REX_NEBULA_RX = re.compile(
    r"roll a six-sided die\. if the result is equal to [^.]*mana value, "
    r"sacrifice [^,.]*, then it deals that much damage to any target",
    re.IGNORECASE,
)


def _captain_rex_nebula_match(tree: ConceptTree) -> bool:
    return bool(_CAPTAIN_REX_NEBULA_RX.search(tree.oracle or ""))


# (11) Ellie, Vengeful Hunter's "Pay 2 life, Sacrifice another creature: ~
# deals 2 damage to target player and gains indestructible until end of
# turn." — the WHOLE ability collapses into a single ``GenericEffect``
# wrapping only the keyword-grant half (``AddKeyword(Indestructible)``) as a
# typed static-ability modification; the damage half is dropped entirely,
# not even as an ``Unimplemented`` residue.
_ELLIE_VENGEFUL_HUNTER_RX = re.compile(
    r"deals \d+ damage to target player and gains indestructible",
    re.IGNORECASE,
)


def _ellie_vengeful_hunter_match(tree: ConceptTree) -> bool:
    return bool(_ELLIE_VENGEFUL_HUNTER_RX.search(tree.oracle or ""))


# (13) Kaboom!'s "For each of them, reveal cards ... until you reveal a
# nonland card, ~ deals damage equal to that card's mana value to that
# player or planeswalker, then you put the revealed cards on the bottom..."
# — the top-level ``TargetOnly(target=Player())`` DOES structurally choose
# the "target players or planeswalkers," but the trailing damage clause
# after the ``RevealUntil`` sub-ability chain (``sub_ability=None``) is
# dropped entirely — no node ties the computed mana-value amount back to
# that established target.
_KABOOM_RX = re.compile(
    r"deals damage equal to that card's mana value to that player or "
    r"planeswalker",
    re.IGNORECASE,
)


def _kaboom_match(tree: ConceptTree) -> bool:
    return bool(_KABOOM_RX.search(tree.oracle or ""))


# (14) Goblin Barrage / Unstable Footing's KICKER-MODE bonus target — "If
# this spell was kicked, it (also) deals N damage to target player or
# planeswalker" (CR 702.33d — "if a player chooses to pay a kicker cost...
# that spell has been kicked") — is a BRAND NEW target choice the kicked
# mode introduces, not a genuine back-reference; phase tags it ``ParentTarget``
# anyway (the SAME bare marker Aggressive Sabotage's genuine back-reference
# uses), and with no sibling player-reaching field in the SAME unit (Goblin
# Barrage's base mode targets ``Typed(Creature)`` only; Unstable Footing's
# base effect has no target at all), ``_unit_has_target`` correctly
# can't resolve it — this module's own documented Fiery-Impulse-collision
# caution (a "deals N instead" modal amendment quoting an EARLIER creature
# target carries the identical tag) forbids loosening that resolution
# generically. Corpus-verified: exactly these 2 cards match the idiom
# corpus-wide.
_KICKER_PTPLANESWALKER_RX = re.compile(
    r"kicked,? it (?:also )?deals \d+ damage to target player or "
    r"planeswalker",
    re.IGNORECASE,
)


def _kicker_ptplayer_match(tree: ConceptTree) -> bool:
    return bool(_KICKER_PTPLANESWALKER_RX.search(tree.oracle or ""))


# ── base_pt_set residual class (ADR-0039 W7 endgame) ─────────────────────
# Four bridges close the final base_pt_set stragglers left after three
# structural closers (a ``LastCreated`` resolved-tag accept, an
# empty-nested-description unit-level fallback, and a modal
# ``mode_abilities`` threaded-target walk — see
# :func:`~mtg_utils._analysis.lanes._base_pt_set` and
# :func:`~mtg_utils._analysis.lanes.
# _iter_base_pt_modal_threaded_statics`). Each census below is corpus-bound
# to EXACTLY its enumerated pins (re-verified 2026-07-11, phase v0.20.0,
# 31,622 commander-legal cards) — no blast-radius slop.
def _unimplemented_descs_anywhere(tree: ConceptTree) -> Iterator[str]:
    """Every ``Unimplemented`` node's description reachable ANYWHERE in the
    tree (unlike :meth:`ConceptTree.effect_residues`, this is NOT scoped to
    ``unit.effects`` — a base_pt_set residue can be nested under a STATIC
    unit or a granted-ability chain, outside ``apply_unimplemented_
    recovery``'s scan scope, per the mtg-utils/CONTEXT.md landmine)."""
    for n in tree.iter_typed():
        if tag_of(n) == "Unimplemented":
            yield getattr(n, "description", "") or ""


# (4) A Stickers-templated ability whose cost is an un-parseable ``{TK}``
# placeholder (Cool Fluffy Loxodon's "{TK}{TK}{TK}{TK}{TK} — Whenever a
# creature enters under your control, ~ becomes a 13/13 Eldrazi creature in
# addition to its other types until end of turn" — Unfinity's sticker-sheet
# templating, CR 123) — phase's cost grammar has no ``{TK}`` token at all,
# parking the WHOLE ability (cost AND effect) as an opaque ``Unimplemented``
# residue, unlike the other three bridges above where only the base-P/T
# CLAUSE fails. Census: 1/31,622 commander-legal (exactly the 1 pin — the
# ONLY {TK}-costed ability corpus-wide whose residue ALSO names the animate
# hook; other Stickers cards' {TK} abilities don't touch base P/T at all).
_BASE_PT_TK_ANIMATE_RX = re.compile(
    r"\{TK\}[^.]*\d+/\d+[^.]*\bin addition to its other types\b", re.IGNORECASE
)


def _base_pt_tk_animate_match(tree: ConceptTree) -> bool:
    return _says(_BASE_PT_TK_ANIMATE_RX, _unimplemented_descs_anywhere(tree))


# (5) RETIRED at the v0.86.0 pin bump: the DYNAMIC "base power and toughness each
# equal to <mana value | X>" scalar (CR 613.4b) now decomposes into the typed
# ``SetPowerDynamic``/``SetToughnessDynamic`` pair (Fractalize is served by the main
# lane's dynamic-pair arm). Captain Rex Nebula regressed differently: v0.86.0 parks
# its WHOLE "Crash Land — Whenever ~ deals damage …" trigger as an
# ``unrecognized_clause_head`` residue whose description is truncated to the
# trigger head — the hook text is not on the tree at all, so no residue-backed
# bridge can serve it. Logged as a lost card, not bridged
# (``base_pt_each_equal_to_dropped``, 2026-07-11 → 2026-09-17).


# (7) A ``BecomeCopy`` "except it's N/N" fixed P/T override with no P/T set
# among its ``additional_modifications`` (Mindlink Mech's "becomes a copy of
# target nonlegendary creature ..., except it's 4/3, ..., and it has flying" —
# CR 707.2/707.9; the flying is the correction layer's) — ZERO trace anywhere
# in the tree for the override, same
# absence-proof shape as the Degavolver/Zuko/keyword-dropped bridges above.
# The standard clone-SHELL idiom ("becomes a copy of X, except it's 0/0
# and has this ability" — Mimeoplasm, Revered One) shares the identical
# missing-additional_modifications gap but is corpus-verified NOT a legacy
# base_pt_set member (the deleted legacy IR engine returned False for it) — the
# ``(?!0/0\b)`` negative lookahead excludes that shell idiom by construction
# rather than re-deriving legacy's own clone-shell carve-out. Census:
# 2/31,622 commander-legal pattern-matched before the 0/0 exclusion, 1 after
# (exactly the 1 pin).
_BASE_PT_BECOMECOPY_PT_RX = re.compile(
    r"becomes a copy of[^.]*except it'?s (?!0/0\b)\d+/\d+", re.IGNORECASE
)


def _base_pt_becomecopy_no_mods_gap(tree: ConceptTree) -> bool:
    """A ``BecomeCopy`` whose exceptions set no power or toughness — none at all,
    or only the ones phase kept or the correction layer restored ("and it has
    flying", ``_card_ir.dropped_keywords``) beside the dropped "except it's 4/3"."""
    return any(
        tag_of(n) == "BecomeCopy"
        and not any(
            tag_of(m) in ("SetPower", "SetToughness")
            for m in list_field(n, "additional_modifications")
        )
        for n in tree.iter_typed()
    )


def _base_pt_becomecopy_no_mods_match(tree: ConceptTree) -> bool:
    return bool(_BASE_PT_BECOMECOPY_PT_RX.search(tree.oracle))


# ── phase v0.66.0 pin bump: the fail-closed ``unbound_subject`` residue ─────
# phase v0.46.0 (#7003, "stop failing open on an unparseable subject") parks
# any clause whose SUBJECT it can't bind as ``Unimplemented(name=
# "unbound_subject")`` with the clause as its description — 183 corpus
# residues at v0.66.0, zero at v0.45.0. Two deck-relevant sub-idioms lost
# their typed node in the flip and are bridged here; the third ("you and X
# each draw") rides card_advantage's recovered-residue read instead.
def _unbound_subject_descs(tree: ConceptTree) -> Iterator[str]:
    """Every ``unbound_subject`` residue's description, ANYWHERE under a
    unit (a planeswalker emblem's granted trigger nests its residue under
    ``CreateEmblem.triggers``, outside the flat ``unit.effects`` walk)."""
    for n in tree.iter_typed():
        if tag_of(n) == "Unimplemented" and (
            getattr(n, "name", None) == "unbound_subject"
        ):
            yield getattr(n, "description", "") or ""


# (a) "the player who/with <superlative> gains control of ~" → donate_makers.
# Ghazbán Ogre / Wild Dogs ("the player with the most life"), Loxodon
# Peacekeeper ("the lowest life total"), Sokenzan Renegade ("the most cards
# in hand"), Thoughtbound Primoc ("controls the most Wizards"), Wild Mammoth
# ("controls the most creatures") — a ``GiveControl{target: SelfRef,
# recipient: Any}`` through v0.45.0, now the residue. The card hands
# ITSELF to whichever player wins the comparison (CR 110.2 — a permanent's
# controller changes only by an effect; the give-away direction is the
# whole point of the card), the same give-away ``_donate_makers`` reads off
# a typed ``GiveControl`` recipient. Anchored to the residue's OWN clause:
# a leading "the player who/with …" superlative subject AND a trailing
# "gains control of ~" self-object — the "'s controller gains control"
# REVENGE idiom the lane excludes never has this subject shape.
_DONATE_SUPERLATIVE_RX = re.compile(
    r"^the player (?:who|with|that) [^.]*\bgains control of ~$", re.IGNORECASE
)
_CONTROL_CHANGE_TAGS = frozenset(
    {"GiveControl", "GainControl", "GainControlAll", "ExchangeControl"}
)


def _no_control_change_node(tree: ConceptTree) -> bool:
    return not any(tag_of(n) in _CONTROL_CHANGE_TAGS for n in tree.iter_typed())


def _donate_superlative_match(tree: ConceptTree) -> bool:
    return _says(_DONATE_SUPERLATIVE_RX, _unbound_subject_descs(tree))


# RETIRED at the v0.86.0 pin bump: phase binds "this emblem" as the damage source
# inside a ``CreateEmblem`` granted trigger again (phase-rs/phase#8169), so the
# ``unbound_subject`` residue is gone and the direct_damage lane serves Chandra,
# Spark Hunter / Koth / Narset structurally (``emblem_self_reference_damage_
# unbound_subject``, 2026-08-29 → 2026-09-17). Chandra, Awakened Inferno's
# opponent-owned "this emblem deals 1 damage to you" emblem is the one member the
# lane does not read (the recipient is the emblem's own controller — the opponent
# — which the player-reaching read files as self-damage); logged, not bridged.


# ── phase v0.66.0 pin bump: the "each <source> … deals damage equal to its
# power" rider ───────────────────────────────────────────────────────────────
# v0.53.0 (#7322, "resolve per-source power in each-X-deals-damage clauses")
# fails the per-source rider CLOSED as ``Unimplemented(name="each_source_
# unrepresentable_rider")``: Master of the Wild Hunt's "Each Wolf tapped this
# way deals damage equal to its power to target creature" was a typed
# ``DealDamage{amount: Ref(Power, Anaphoric), target: Typed(Creature)}`` at
# v0.45.0 (the one commander-legal member; Season's Beatings is not legal).
# The clause is single-target creature burn scaled on each source's own
# power (CR 120.3 — damage dealt to a creature by a creature source; the
# ``creature_ping`` doer shape) — served for both keys off the residue's own
# text, gated on there being NO typed creature-reaching damage node left.
_EACH_SOURCE_RIDER_RX = re.compile(
    r"\bdeals damage equal to its power to (?:target|another target|each) creature\b",
    re.IGNORECASE,
)


def _each_source_rider_descs(tree: ConceptTree) -> Iterator[str]:
    for n in tree.iter_typed():
        if tag_of(n) == "Unimplemented" and (
            getattr(n, "name", None) == "each_source_unrepresentable_rider"
        ):
            yield getattr(n, "description", "") or ""


def _no_creature_reaching_damage_node(tree: ConceptTree) -> bool:
    for n in tree.iter_typed():
        if tag_of(n) in DAMAGE_EFFECT_TAGS and "Creature" in (
            filter_core_types(damage_recipient(n))
        ):
            return False
    return True


def _each_source_rider_match(tree: ConceptTree) -> bool:
    return _says(_EACH_SOURCE_RIDER_RX, _each_source_rider_descs(tree))


# ── The scaling/restricted/note-type "Add mana" residue class → ramp ────────
# NARROWED (ADR-0039 task #82): 22 of the former 24-name enumeration
# graduated into ``tree_synthesis._arm_ramp_dropped_add_mana_clause`` — a
# per-NODE regex over each ``Unimplemented`` node's OWN ``description``
# (never the whole-card oracle), which structurally cannot hit a created
# TOKEN's reminder-text ability (a ``Token`` effect node carries no
# oracle-echoing ``description`` field at all — Deadly Derision / T'Challa's
# Treasure/Vibranium tokens corpus-verified this session to never produce a
# matching node), closing the over-fire the old whole-card-regex plan
# would have hit WITHOUT needing the name enumeration as the safety rail.
#
# NARROWED again (task #87): Braid of Fire GRADUATED off this row.
# ``crosswalk.build_concept_tree`` now carries a dedicated ``"keyword"``
# ``AbilityUnit`` origin (:func:`mtg_utils._card_ir.crosswalk.
# _keyword_effect_units`) that walks ``root.keywords`` for an
# ``EffectCost``-tagged variant (Cumulative Upkeep's own effect payload) and
# decorates its ``effect`` field the same way any other origin's effect
# chain is decorated — Braid of Fire's "Add {R}" is now a real
# ``effect_concepts("ramp")`` hit, read by this lane's FIRST branch
# (``crosswalk_signals._ramp``) with no bridge involved. Corpus-swept: the
# v0.23.0 EffectCost-keyword census is exactly 9 commander-legal cards (all
# ``CumulativeUpkeep``) — Aboroth, Braid of Fire, Herald of Leshrac,
# Infernal Darkness, Jötun Grunt, Karplusan Minotaur, Psychic Vortex,
# Sheltering Ancient, Varchild's War-Riders; only Braid of Fire's own
# ``Mana`` effect tag maps to a ported concept (``ramp``) — the rest
# surface as ``other`` and open no membership by construction (a silent,
# correct no-op, not a suppressed match), except two SECONDARY genuine
# gains the new origin's general per-unit reads independently produce
# (adjudicated, not this row's concern): Jötun Grunt's
# ``PutAtLibraryPosition`` target (an unowned "single graveyard" filter)
# now reaches ``_graveyard_matters``'s per-effect InZone-Graveyard arm,
# correctly defaulting to scope "you" (CR 400.7 — the SAME no-owner-field
# default the lane already applies to every other effect shape); Varchild's
# War-Riders' ``Token`` effect (a genuine creature-token maker) now reaches
# ``_type_matters_go_wide``'s token-maker arm (ii), opening its own
# ``Warrior`` CLASS_TRIBE at low confidence — the same reconciliation
# Kalitas/Daxos already get, working for the first time on a card the
# substrate gap previously hid entirely.
#
# The 1 name left is genuinely un-synthesizable by ANY current arm:
# Raggadragga, Goreguts Boss is a mana-ability-HAVER support card (creatures
# WITH a mana ability get +2/+2 and untap on attack) — legacy's own
# ``_MANA_DORK_SUPPORT_MIRROR`` classification, not an add-mana clause at
# all; phase parks BOTH its abilities as a structure-parser failure with no
# "add ... mana" text anywhere (its filter predicate "with a mana ability"
# is the real, deeper grammar gap — a matters-lane idiom bundled into this
# row's enumeration, not this row's own residue class, and not a
# keywords-field idiom either — its ``keywords`` list is empty). Stays a
# name-keyed bridge until its OWN grammar gap closes.
_RAMP_DROPPED_NAMES: frozenset[str] = frozenset(
    {
        "Raggadragga, Goreguts Boss",
    }
)


def _ramp_dropped_clause_gap(tree: ConceptTree) -> bool:
    return not tree.is_type("Land") and not tree.effect_concepts("ramp")


def _ramp_dropped_clause_match(tree: ConceptTree) -> bool:
    return tree.name in _RAMP_DROPPED_NAMES


# ── Earth Rumble Wrestlers → land_creatures_matter ───────────────────────────
# "~ gets +1/+0 and has trample as long as you control a land creature or a
# land entered the battlefield under your control this turn." — a
# ``_matters``-style CONDITION-REFERENCE payoff (CR 305/110.1's "land
# creature" concept combined via an Or with a landfall self-state check);
# phase's condition parser fails the compound Or, parking the WHOLE
# condition as ``T_condition__Unrecognized`` — the "land creature" reference
# survives only in that node's own ``text`` field (a typed field, not a
# whole-card regex).
_LAND_CREATURE_RX = re.compile(r"land creature", re.IGNORECASE)


def _unrecognized_says(tree: ConceptTree, rx: re.Pattern[str]) -> bool:
    """Whether an ``Unrecognized`` condition / filter node's own ``text`` says
    ``rx`` — the clause phase parked whole there."""
    return any(
        tag_of(n) == "Unrecognized" and rx.search(getattr(n, "text", "") or "")
        for n in tree.iter_typed()
    )


def _land_creatures_condition_ref_gap(tree: ConceptTree) -> bool:
    return _unrecognized_says(tree, _LAND_CREATURE_RX)


def _land_creatures_condition_ref_match(tree: ConceptTree) -> bool:
    return _land_creatures_condition_ref_gap(tree)


# ── exile_matters bridges (ADR-0039 W7, 2026-07-12) ──────────────────────────


# (1) Mairsil, the Pretender / Rex, Cyber-Hound — "~ has all activated
# abilities of all cards [you own] in exile with [a] <kind> counter[s] on
# them" (CR 113.10 — an effect that ADDS an ability). Phase's static parser
# recognizes the line but fails to structure it (the SAME failure family as
# Bello's animate line): ``Unimplemented(name='static_structure')`` with no
# ``GrantAbility``/``GrantStaticAbility`` node anywhere for the granted-
# ability-suite idiom. Grouped as ONE idiom class (same diagnostic name,
# same clause shape — "has all activated abilities" is the load-bearing
# anchor, not the counter-kind word).
_MAIRSIL_REX_RX = re.compile(
    r"has all (?:the )?activated abilities of all cards (?:you own )?in"
    r" exile with [^.]* counters? on (?:it|them)",
    re.IGNORECASE,
)


def _mairsil_rex_gap(tree: ConceptTree) -> bool:
    # The static_structure residue carrying THIS clause, not any static failure.
    return _says(_MAIRSIL_REX_RX, _static_parse_failure_descs(tree))


def _mairsil_rex_match(tree: ConceptTree) -> bool:
    return _says(_MAIRSIL_REX_RX, _static_parse_failure_descs(tree))


# (2) Grolnok, the Omnivore's row retired at phase v0.104.0: the recovery stage
# reads its cast-from-exile residue (exile_matters's recovered cast_from_zone arm).


# (3) Candlekeep Inspiration — "Until end of turn, creatures you control
# have base power and toughness X/X, where X is the number of cards you own
# in exile and in your graveyard that are instant cards, are sorcery cards,
# and/or have an Adventure" (CR 107.3 X-as-placeholder / 613.4c
# characteristic-defining). A THIRD diagnostic name —
# ``Unimplemented(name='creatures')`` — the whole dynamic P/T-setter clause
# dropped wholesale with no ``SetDynamicPower``/``SetDynamicToughness`` pair
# anywhere in the tree.
def _creatures_unimpl_descs(tree: ConceptTree) -> Iterator[str]:
    return tree.residues("creatures")


_CANDLEKEEP_RX = re.compile(
    r"where x is the number of cards you own in exile", re.IGNORECASE
)


def _candlekeep_gap(tree: ConceptTree) -> bool:
    return tree.has_residue("creatures")


def _candlekeep_match(tree: ConceptTree) -> bool:
    return _says(_CANDLEKEEP_RX, _creatures_unimpl_descs(tree))


# (4) Close Encounter — "As an additional cost to cast this spell, choose a
# creature you control or a warped creature card you own in exile" (CR
# 601.2f additional cost). ZERO residue anywhere: ``unit.costs`` is empty
# and no ``Unimplemented`` node carries the clause text either (confirmed
# via direct tree dump) — an ABSENCE proof, the Degavolver precedent, since
# there is no residue node to read.
_CLOSE_ENCOUNTER_RX = re.compile(
    r"warped creature card you own in exile", re.IGNORECASE
)


def _close_encounter_gap(tree: ConceptTree) -> bool:
    if any(c.role == "cost" for c in tree.iter_concepts()):
        return False
    return not any(
        "Exile" in filter_inzone_zones(getattr(n, "filter", None))
        or "Exile" in filter_inzone_zones(getattr(n, "target", None))
        for n in tree.iter_typed()
    )


def _close_encounter_match(tree: ConceptTree) -> bool:
    return bool(_CLOSE_ENCOUNTER_RX.search(tree.oracle or ""))


# (5) Kaya the Inexorable — the -7 emblem's granted trigger's OWN
# description names "from your hand, from your graveyard, or from among
# cards you own in exile" (CR 601.3 cast permission), but the granted
# ``CastFromZone`` effect's target filter carries ONLY the hand-zone
# branch — the graveyard/exile alternate-source clause is dropped from the
# target filter entirely. Anchored to the OWNING trigger's own description
# (not a whole-card scan), mirroring the module's ``_unknown_mode_*``
# per-node last-resort family.
def _kaya_emblem_cast_from_exile_drop(tree: ConceptTree) -> bool:
    for n in tree.iter_typed():
        if tag_of(n) != "CreateEmblem":
            continue
        for trig in getattr(n, "triggers", None) or []:
            desc = (getattr(trig, "description", "") or "").lower()
            if "in exile" not in desc:
                continue
            execute = getattr(trig, "execute", None)
            eff = getattr(execute, "effect", None) if execute else None
            if tag_of(eff) != "CastFromZone":
                continue
            target = getattr(eff, "target", None)
            if "Exile" not in filter_inzone_zones(target):
                return True
    return False


# ── voltron_matters bridges (ADR-0039 W7, 2026-07-12) ─────────────────────────

# The attachment subtypes the voltron bridges gate on (CR 205.3g).
_VOLTRON_SUBTYPES: frozenset[str] = frozenset({"aura", "equipment", "role"})

# (1) Judgment Bolt / Animal Friend / Sage's Reverie — the SAME idiom class:
# an Aura/Equipment ATTACHMENT-COUNT scaling clause ("for each Aura/
# Equipment ... attached", "where X is the number of Equipment you
# control") that phase drops entirely — the corresponding count/value node
# is a bare ``Fixed`` (Animal Friend's PutCounter count=Fixed(1), Sage's
# Reverie's Draw count=Fixed(1) and AddPower/AddToughness value=1, Judgment
# Bolt's DealDamage carries no second recipient/scaling node at all) with
# NO ``ObjectCount``/``Aggregate`` scoped to Equipment/Aura anywhere in the
# tree to descend into (CR 301.5/303.4/107.3). Tightly anchored (not the
# legacy ``VOLTRON_PAYOFF_REGEX`` bare "equipment you control" branch,
# which over-fires on Affinity-for-Equipment reminder text and imperative
# attach-ACTION clauses — see the census note below): requires "for each
# Aura/Equipment ... attached" IN THE SAME CLAUSE, or the "where X is the
# number of Equipment you control" scaling frame specifically.
_VOLTRON_SCALING_RX = re.compile(
    r"\bfor each (?:aura|equipment)\b[^.]*\battached\b"
    r"|\bwhere x is the number of equipment you control\b",
    re.IGNORECASE,
)


def _voltron_scaling_gap(tree: ConceptTree) -> bool:
    for n in tree.iter_typed():
        if tag_of(n) == "ObjectCount":
            filt = getattr(n, "filter", None)
        else:
            filt = aggregate_filter(n)
        if filt is not None and (
            {s.lower() for s in filter_subtypes(filt)} & _VOLTRON_SUBTYPES
        ):
            return False
    return True


def _voltron_scaling_match(tree: ConceptTree) -> bool:
    return bool(_VOLTRON_SCALING_RX.search(tree.oracle or ""))


# (2) Warchanter Skald — "Whenever ~ becomes tapped, if it's enchanted or
# equipped, create a 2/1 red Dwarf Berserker creature token" (CR 301.5c /
# 303.4c). The trigger's OWN ``condition`` field is ``None`` — "if it's
# enchanted or equipped" survives ONLY inside the trigger's whole-clause
# ``description`` string, indistinguishable from a genuinely-absent
# condition on any other trigger. Anchored to the SPECIFIC trigger node
# (mode='Taps', condition is None) rather than a whole-card scan.
def _warchanter_condition_gap(tree: ConceptTree) -> bool:
    for unit in tree.iter_units("trigger"):
        if getattr(unit.node, "mode", None) != "Taps":
            continue
        if getattr(unit.node, "condition", None) is None:
            return True
    return False


def _warchanter_condition_match(tree: ConceptTree) -> bool:
    for unit in tree.iter_units("trigger"):
        if getattr(unit.node, "mode", None) != "Taps":
            continue
        desc = (getattr(unit.node, "description", "") or "").lower()
        if "enchanted or equipped" in desc or "equipped or enchanted" in desc:
            return True
    return False


# ``_no_typed_discard_node`` — the gap for the dropped-clause bridge below
# (Mindculling's row retired at phase v0.118.0, which types its discard): no
# ``Discard``/``DiscardCard``-tagged node reachable ANYWHERE in the tree,
# (a broad, self-retiring absence proof; the narrow per-card ``match`` below
# is what keeps each bridge a scalpel, not a lane).
def _no_typed_discard_node(tree: ConceptTree) -> bool:
    return not any(tag_of(n) in ("Discard", "DiscardCard") for n in tree.iter_typed())


# Fungal Shambler's "Whenever ~ deals damage to an opponent, you draw a
# card and that opponent discards a card." — phase structures the FIRST
# conjunct (a typed ``Draw{recipient: Controller}``) but the SECOND
# conjunct drops WHOLESALE: zero trace anywhere in the tree, not even an
# ``Unimplemented`` residue (CR 701.9). Corpus-verified sole hit, 2026-07-12,
# phase v0.20.0, 31,622 commander-legal.
_FUNGAL_SHAMBLER_RX = re.compile(
    r"deals damage to an opponent, you draw a card and that opponent "
    r"discards a card",
    re.IGNORECASE,
)


def _fungal_shambler_match(tree: ConceptTree) -> bool:
    return bool(_FUNGAL_SHAMBLER_RX.search(tree.oracle or ""))


# Driven // Despair's "Despair" half never gets a phase record at all (the
# SAME Aftermath-back-half gap ``opponent_discard``'s own W2c text-only-
# tree arm closes for Consign // Oblivion) — this face's granted-ability
# quoted text ("Whenever this creature deals combat damage to a player,
# that player discards a card.") is a "that player" BACK-REFERENCE with no
# "target opponent"/"target player"/"each player" anchor
# :data:`~mtg_utils._analysis.lanes._TEXT_ONLY_OPP_DISCARD_
# RX` requires — correctly NOT matched by the existing last-resort sweep
# (see that regex's own module comment). Gap is "no REAL (phase-parsed)
# unit anywhere" rather than a bare ``not tree.units`` — this exact face's
# text ALSO trips an UNRELATED ``apply_tree_synthesis`` arm (a whole-card
# scan matching the SAME "deals combat damage to a player" wording), which
# appends a synthetic ``origin="synth"`` wrapper unit onto the tree BEFORE
# this lane ever runs; ``all(u.origin == "synth" for u in tree.units)``
# generalizes the main lane's own zero-unit check (vacuously true for a
# genuinely empty tuple too) so the gap still holds. The narrow per-card
# match keeps this a scalpel (Consign // Oblivion's "Oblivion" face is
# ALSO a no-real-unit tree but its own "Target opponent discards two
# cards" text doesn't match this bridge's back-reference-shaped anchor —
# it's already served by the pre-existing sweep instead). Corpus-verified
# sole hit, 2026-07-12, phase v0.20.0, 31,622 commander-legal.
_DRIVEN_DESPAIR_RX = re.compile(
    r"deals combat damage to a player, that player discards a card",
    re.IGNORECASE,
)


def _driven_despair_gap(tree: ConceptTree) -> bool:
    return tree.is_text_only


def _driven_despair_match(tree: ConceptTree) -> bool:
    return bool(_DRIVEN_DESPAIR_RX.search(tree.oracle or ""))


# ── Rock Hydra → plus_one_matters ────────────────────────────────────────────
# "For each 1 damage that would be dealt to ~, if it has a +1/+1 counter on
# it, remove a +1/+1 counter from it and prevent that 1 damage." (CR 122.1,
# a P1P1 self-condition damage-prevention replacement) — phase's static
# parser fails the WHOLE line (the SAME ``static_structure`` residue shape
# Bello, Bard of the Brambles's bridge reads), so no typed HasCounters/
# QuantityCheck condition node exists anywhere for the existing condition-
# site arms to reach. ADR-0039 W8 (2026-07-12).
_ROCK_HYDRA_RX = re.compile(r"if it has a \+1/\+1 counter on it", re.IGNORECASE)


def _rock_hydra_gap(tree: ConceptTree) -> bool:
    # The static_structure residue carrying THIS clause, not any static failure.
    return _says(_ROCK_HYDRA_RX, _static_parse_failure_descs(tree))


def _rock_hydra_match(tree: ConceptTree) -> bool:
    return _says(_ROCK_HYDRA_RX, _static_parse_failure_descs(tree))


# ── named_synergy: a named reference phase parks or drops ────────────────────
# The ``_named_synergy`` lane reads a typed ``Named`` reference to a permanent
# (``reads.named_permanent_refs`` — the Named-context classifier this row once
# stood in for). This row serves the cards whose named clause phase leaves no
# typed ``Named`` permanent filter for: Sheltered Valley's replacement and
# Ominous Traveler's perpetual grant are parked whole as residues; Goblin
# Artisans' counter clause and Gollum's "dealt combat damage this game by a
# creature named …" are dropped. The match is the NAMED_PERMANENT_REGEX idiom
# the lane's serve pool uses. A card that renames itself (Tenth District Hero's
# "becomes a legendary creature named Mileva", a typed ``SetTextName``) names
# nothing to look for: phase typed the clause the idiom reads, so the gap closes.
_NAMED_SYNERGY_RE = re.compile(NAMED_PERMANENT_REGEX, re.IGNORECASE)


def _named_synergy_gap(tree: ConceptTree) -> bool:
    return not named_permanent_refs(tree.iter_typed()) and not tree.has_typed(
        "SetTextName"
    )


def _named_synergy_match(tree: ConceptTree) -> bool:
    return bool(_NAMED_SYNERGY_RE.search(_REMINDER_RX.sub(" ", tree.oracle or "")))


# ── creatures_matter residual class (ADR-0039 W8 finisher) ──────────────────
# Four bridges close the last of the key's 53-card true-gap tail (the
# TOKEN_MAKER_CROSS_OPEN / SYMMETRIC / BLOCKING_OR_ATTACKING / SUBTYPE_
# TRIBAL_YOU / DEVOUR / TRIBAL_SHARESQUALITY / OPPONENT_SCOPE / NAMED_SELF
# classes plus a cost-reduction (CR 601.2f) / self-CDA (CR 604.3/613.4a) /
# graveyard-zone (CR 400.2) / chosen-type-population (CR 205.3) shed set
# stay adjudicated NOT ported — see :func:`~mtg_utils._deck_forge.
# crosswalk_signals._creatures_matter`'s own docstring for the full
# accounting). A Formidable activation-restriction arm (CR 602.5/207.2c)
# landed structurally this session (:func:`~mtg_utils._deck_forge.
# crosswalk_signals._creatures_matter_formidable_condition` — a bespoke
# typed condition tag, not a bridge) alongside two tiny structural
# container-descent reads (a FlipCoins win-branch count operand and a
# reanimation target filter's nested ``Cmc``-property count operand,
# both :mod:`crosswalk_signals` too) — genuinely typed data the crosswalk
# simply wasn't reading yet, not a phase gap a bridge exists to paper
# over.


# (1) Lightning Runner's "untap all creatures you control" (CR 701.26) —
# the pay-{E} sub-ability chain IS structured (GainEnergy -> PayEnergy ->
# AdditionalPhase all typed), but the "untap all creatures you control"
# clause between them carries NO node at all, not even an Unimplemented
# residue: the SAME absence-proof gap shape as the direct_damage "ZERO
# trace" bridges above. Anchored to the card's full
# surrounding sentence (not the bare "untap all creatures you control"
# substring, which alone hits 32 commander-legal cards — Vitalize,
# Aurelia, Drumbellower, … — every one of them ALREADY structurally read
# by :func:`~mtg_utils._analysis.lanes.
# _mass_untap_creature_filter`'s own SetTapState walk, so the shared gap
# below stands every one of them down on its own).
_LIGHTNING_RUNNER_UNTAP_RX = re.compile(
    r"pay eight \{E\}\. if you pay, untap all creatures you control, and "
    r"after this phase, there is an additional combat phase",
    re.IGNORECASE,
)


def _lightning_runner_gap(tree: ConceptTree) -> bool:
    return not any(tag_of(n) == "SetTapState" for n in tree.iter_typed())


def _lightning_runner_match(tree: ConceptTree) -> bool:
    return bool(_LIGHTNING_RUNNER_UNTAP_RX.search(tree.oracle or ""))


# (6) Moku, Meandering Drummer's "Moku gets +2/+1 AND CREATURES YOU CONTROL
# GAIN HASTE until end of turn" (CR 113.10 ability grant) — phase folds
# BOTH clauses into ONE ``S_static_abilities`` def whose ``affected`` is
# ``SelfRef`` (Moku's own +2/+1) even though the SAME def's own
# ``modifications`` list also carries the team ``AddKeyword('Haste')`` —
# an upstream mis-scope (the def's OWN ``description`` still names "and
# creatures you control gain haste" verbatim, so the grant text survives,
# just attributed to the wrong ``affected`` population for
# :func:`~mtg_utils._analysis.lanes.
# _iter_creatures_matter_static_defs`'s ``affected``-filter check to find
# it as a team anthem).
_MOKU_HASTE_GRANT_RX = re.compile(
    r"gets? \+\d+/\+\d+ and creatures you control gain haste", re.IGNORECASE
)


def _moku_haste_grant_gap(tree: ConceptTree) -> bool:
    return _selfref_def_says(tree, _MOKU_HASTE_GRANT_RX)


def _moku_haste_grant_match(tree: ConceptTree) -> bool:
    return _moku_haste_grant_gap(tree)


def _hollow_static_says(tree: ConceptTree, rx: re.Pattern[str]) -> bool:
    """The gap every hollow-static bridge shares: one of phase's hollow static
    defs (:meth:`ConceptTree.hollow_statics` — ``affected: SelfRef``, an EMPTY
    ``modifications`` list) carries the clause in its ``description``. Keyed on
    the clause itself, so the gap goes False — RETIRE-READY, not pattern rot —
    the moment phase structures THAT line, whatever else stays hollow."""
    return _says(rx, tree.hollow_statics())


def _oracle_says(tree: ConceptTree, rx: re.Pattern[str]) -> bool:
    return bool(rx.search(tree.oracle or ""))


# (8) Illusionist's Gambit → extra_combats. "Remove all attacking creatures
# from combat and untap them. After this phase, there is an additional
# combat phase. Each of those creatures attacks that combat if able. They
# can't attack you or planeswalkers you control that combat." — the
# ``Condition_If`` clause grammar swallows the WHOLE sentence (a phase
# ``SwallowedClause`` parse warning fires on it, unchanged since phase
# v0.20.0 through v0.23.0), leaving the card's one static ability def with
# ``affected: SelfRef`` and an EMPTY ``modifications`` list (a hollow static,
# :func:`_hollow_static_says`), no ``AdditionalPhase`` node of any kind
# reachable anywhere on the tree.
_ILLUSIONISTS_GAMBIT_RX = re.compile(
    r"after this phase, there is an additional combat phase", re.IGNORECASE
)


def _illusionists_gambit_gap(tree: ConceptTree) -> bool:
    return _hollow_static_says(tree, _ILLUSIONISTS_GAMBIT_RX)


def _illusionists_gambit_match(tree: ConceptTree) -> bool:
    return _oracle_says(tree, _ILLUSIONISTS_GAMBIT_RX)


# ── task B-3: keep_n_wrath — the Shape-B walk + Unimplemented-choose bridge ──
# Single home for the keep-N text/structure reads (verified-review F1/F9/F10):
# the lane imports the Shape-B walk + regexes from here, and the bridge's gap
# is "the lane's OWN accepted read finds nothing" — so a landed-but-rejected
# chain keeps bridge eligibility, and a landed-and-accepted one stands it down.
KNW_REST_RX = re.compile(r"(?:then )?(?:sacrifices?|destroys?) the rest", re.IGNORECASE)
_KNW_RANDOM_RX = re.compile(r"at random", re.IGNORECASE)
# A LANDS choose feeding the rest-clause (Limited Resources; Balance's lands
# arm) — mass land denial, the class KEEP_N_CHOOSE_TYPES exists to exclude.
# Balance's creature arm rides "the same way", which no bounded text read can
# honestly attribute — adjudicated excluded, conservatively (F1).
_KNW_LAND_CHOOSE_RX = re.compile(
    r"chooses? [^.\n]*\blands?\b[^.\n]*(?:then )?sacrifices? the rest",
    re.IGNORECASE,
)
# Core-type gate (the types of ``crosswalk.SWEPT_PERMANENT_TYPES``): Land
# deliberately absent — a land reset is denial, not a board reset.
KEEP_N_CHOOSE_TYPES = frozenset(
    {"Creature", "Permanent", "Planeswalker", "Artifact", "Enchantment"}
)


def _knw_one_sided(unit: AbilityUnit, effect_node: object) -> bool:
    """The keep-N reaches only opponents: the owning wrapper's ``player_scope``
    is Opponent ("each opponent chooses …"), or the trigger fires only during
    an opponent's turn ("that player chooses …" — Archfiend of Depravity)."""
    return effect_owner_player_scope(unit.node, effect_node) == "Opponent" or (
        unit.origin == "trigger"
        and trigger_turn_constraint(unit.node) == "OnlyDuringOpponentsTurn"
    )


def keep_n_casr_reads(tree: ConceptTree) -> list[tuple[str, str]]:
    """(scope, raw) per first-class ``ChooseAndSacrificeRest`` node whose
    ``sacrifice_filter`` core is in ``KEEP_N_CHOOSE_TYPES`` (Cataclysm class).
    Both chooser_scope values fire (Tragic Arrogance's you-pick-for-all resets
    every board too). Scope "opponents" when the owning wrapper is scoped to
    opponents — phase v0.94.0 moved No One Will Hear Your Cries onto this node
    with ``player_scope: Opponent`` (Liliana, Dreadhorde General's -9 and
    Ajani, Nacatl Avenger's -4 carried it all along); "each" otherwise."""
    out: list[tuple[str, str]] = []
    for unit in tree.iter_units():
        for c in unit.effects:
            if tag_of(c.node) != "ChooseAndSacrificeRest":
                continue
            # Type WORDS, not bare core types: Single Combat's filter is
            # {AnyOf: [Creature, Planeswalker]}, which filter_core_types skips.
            sac_filter = getattr(c.node, "sacrifice_filter", None)
            if not set(_filter_type_words(sac_filter)) & KEEP_N_CHOOSE_TYPES:
                continue
            scope = "opponents" if _knw_one_sided(unit, c.node) else "each"
            out.append((scope, c.raw or ""))
    return out


def keep_n_shape_b_reads(tree: ConceptTree) -> list[tuple[str, str]]:
    """(scope, raw) per ACCEPTED Shape-B keep-N chain: a gated ``TargetOnly``
    choose followed by a ``Sacrifice``/``Destroy`` whose target is the
    ``TrackedSet`` back-reference. The one walk both the lane (its Shape-B
    arm) and the bridge's gap consume — acceptance means core types in
    ``KEEP_N_CHOOSE_TYPES`` AND a resolvable scope (symmetric ScopedPlayer/
    All → "each"; You under an Opponent player_scope or an
    OnlyDuringOpponentsTurn trigger → "opponents"), and each Shape-C chain
    (:func:`_keep_n_tracked_rest`: Duneblast)."""
    out: list[tuple[str, str]] = []
    for unit in tree.iter_units():
        pending: str | None = None
        for c in unit.effects:
            t = tag_of(c.node)
            if t == "TargetOnly":
                pending = None
                target = getattr(c.node, "target", None)
                if target is None or not (
                    set(filter_core_types(target)) & KEEP_N_CHOOSE_TYPES
                ):
                    continue
                ctrl = filter_controller(target)
                # One-sidedness first: phase v0.104.0 binds Archfiend of
                # Depravity's "that player chooses" (an opponent's end step) as
                # ScopedPlayer under an All wrapper, the symmetric shape.
                if ctrl in ("You", "ScopedPlayer") and _knw_one_sided(unit, c.node):
                    pending = "opponents"
                elif chosen_by_each_player_of_their_own(unit.node, c.node):
                    pending = "each"
                continue
            if (
                pending
                and t in ("Sacrifice", "Destroy")
                and tag_of(getattr(c.node, "target", None)) == "TrackedSet"
            ):
                out.append((pending, c.raw or ""))
                pending = None
        out.extend(_keep_n_tracked_rest(unit))
    return out


def _keep_n_tracked_rest(unit: AbilityUnit) -> list[tuple[str, str]]:
    """(scope, raw) per Shape-C keep-N chain: phase's
    ``ChooseObjectsIntoTrackedSet`` of the kept objects, then a ``DestroyAll`` /
    ``SacrificeAll`` over the same types that spares the tracked set ("Choose up
    to one creature. Destroy the rest." — Duneblast; Mount Doom's "Choose up to
    two creatures, then destroy the rest"). Scope as Shape B's: "each", or
    "opponents" when one-sided."""
    out: list[tuple[str, str]] = []
    chosen = False
    for c in unit.effects:
        t = tag_of(c.node)
        if t == "ChooseObjectsIntoTrackedSet":
            chosen = bool(
                set(filter_core_types(getattr(c.node, "filter", None)))
                & KEEP_N_CHOOSE_TYPES
            )
            continue
        target = getattr(c.node, "target", None)
        if (
            chosen
            and t in ("DestroyAll", "SacrificeAll")
            and set(filter_core_types(target)) & KEEP_N_CHOOSE_TYPES
            and spares_tracked_set(target)
        ):
            scope = "opponents" if _knw_one_sided(unit, c.node) else "each"
            out.append((scope, c.raw or ""))
            chosen = False
    return out


def _knw_gap(tree: ConceptTree) -> bool:
    return not (keep_n_casr_reads(tree) or keep_n_shape_b_reads(tree))


def _knw_match(tree: ConceptTree) -> bool:
    oracle = tree.oracle or ""
    return (
        bool(KNW_REST_RX.search(oracle))
        and not _KNW_RANDOM_RX.search(oracle)
        and not _KNW_LAND_CHOOSE_RX.search(oracle)
    )


# ── task B-5: combat_choice_makers — no typed choose-attackers/blockers node ─
_COMBAT_CHOICE_RX = re.compile(
    r"\bchoose (?:which creatures? (?:attack|block)|how those creatures? block)\b",
    re.IGNORECASE,
)


def _combat_choice_gap(tree: ConceptTree) -> bool:
    """The choose-attackers/blockers clause itself is still parked as an
    effect-position residue — goes False when a phase bump lands a typed
    choose-attackers/choose-blockers effect node for THAT clause, even if an
    unrelated "choose" line stays parked (Berserker's Frenzy parks two)."""
    return _says(_COMBAT_CHOICE_RX, tree.effect_residues())


def _combat_choice_match(tree: ConceptTree) -> bool:
    return _oracle_says(tree, _COMBAT_CHOICE_RX)


# (Predefined-token bridges: none live.)


# ── folded-object text-only lifeloss (ADR-0025, 2026-07-25) ──────────────────
# A wholly phase-uncovered folded object (the dungeon Tomb of Annihilation)
# gets ONLY a zero-unit text-only ConceptTree (ADR-0038 W2c generalized —
# ``_ir_lookup._text_only_tree``, ``units=()``): no LoseLife node exists for
# the lifeloss lane's typed reads, so the room text "Each player loses 1
# life" serves nothing. The bounded symmetric-bleed idiom rides a
# missing_face bridge instead — this is what carries Acererak's fold to the
# ADR-0025 flagship conclusion (self-bleed → the deck wants lifegain
# sustain). CR 309 (dungeons) / CR 119.3 throughout.
_EACH_PLAYER_LOSES_RX = re.compile(r"\beach player loses \d+ life\b", re.IGNORECASE)


def _text_only_tree_gap(tree: ConceptTree) -> bool:
    """No PHASE-BUILT unit == the W2c/ADR-0025 text-only shape
    (``_text_only_tree`` builds ``units=()``; the production pipeline's
    ``apply_tree_synthesis`` may then append ``origin="synth"`` bucket-B
    units — Tomb's Atropal line synthesizes a token-maker marker — which
    carry no typed ``LoseLife`` either, so they don't count as coverage).
    Goes False the moment phase covers the object (its tree then carries a
    real-origin unit, and the typed LoseLife reads own it)."""
    return tree.is_text_only


def _each_player_loses_match(tree: ConceptTree) -> bool:
    return bool(_EACH_PLAYER_LOSES_RX.search(tree.oracle or ""))


# ── phase v0.94.0 regressions (2026-09-26) ──────────────────────────────────────
# (1) damage_prevention — through v0.86.0 phase structured a static CR 615.1
# prevention line ("Prevent all damage that would be dealt to …", "… prevent
# that damage", "… prevent all but 1 of that damage") as a ``DamageDone``
# REPLACEMENT with ``shield_kind {Prevention}``, which the bucket-B
# ``synth_damage_prevention`` arm reads. v0.94.0's replacement parser
# recognizes the line and then fails it: the replacement is gone and the WHOLE
# line survives only as an ``Unimplemented`` residue — ``replacement_structure``
# ("Replacement pattern matched but line failed replacement parser: <line>";
# Light of Sanction, Well-Laid Plans, Ironscale Hydra, Hyperion) or, inside a
# "Choose target creature." chain, ``unparsed_replacement`` (Silhouette). The
# match is the CR 615.1a "prevent" verb over those residues' text. A
# prevent-and-reflect card ("When damage is prevented this way, …" — Phyrexian
# Vindicator, Stuffy Doll Avatar) carries the same residues but was never a
# member (Vindicator is damage_redirect's), so it stays out: a bridge restores
# the serving the regression took, never more. The gap keys on a residue that
# carries the prevention clause itself, so an unrelated residue of the same
# name left behind never masks a phase fix (RETIRE-READY, not pattern rot).
_PREVENTION_RESIDUE_NAMES = ("replacement_structure", "unparsed_replacement")
_PREVENTION_SHIELD_RX = re.compile(
    r"\bprevent (?:all (?:but \d+ of )?(?:that )?damage|that damage)\b",
    re.IGNORECASE,
)
_PREVENTED_THIS_WAY_RX = re.compile(r"\bprevented this way\b", re.IGNORECASE)


def _prevention_residue_descs(tree: ConceptTree) -> Iterator[str]:
    for name in _PREVENTION_RESIDUE_NAMES:
        yield from tree.residues(name)


def _prevention_parse_failure_gap(tree: ConceptTree) -> bool:
    return _says(_PREVENTION_SHIELD_RX, _prevention_residue_descs(tree))


def _prevention_parse_failure_match(tree: ConceptTree) -> bool:
    return _oracle_says(tree, _PREVENTION_SHIELD_RX) and not _oracle_says(
        tree, _PREVENTED_THIS_WAY_RX
    )


# (2) A conditional damage shield → damage_prevention. Camel's "As long as this
# creature is attacking, prevent all damage Deserts would deal to this creature
# and to creatures banded with this creature" (CR 615.1a) — v0.86.0 parsed it as
# a Prevention replacement; v0.94.0 left a hollow static def with an empty
# ``modifications`` list; v0.118.0 fails the whole line closed as an
# ``as_long_as_gate`` residue, the gap's carrier, as it does Spirit of
# Resistance's "As long as you control a permanent of each color, prevent all
# damage that would be dealt to you". The damage must be dealt TO something:
# Togglodyte's "prevent all damage it would deal" is its own drawback.
_PREVENTED_DAMAGE_TO_RX = re.compile(
    r"\bprevent all damage [^.]*\b(?:would be dealt|would deal) to\b", re.IGNORECASE
)


def _prevention_gated_gap(tree: ConceptTree) -> bool:
    return _says(_PREVENTED_DAMAGE_TO_RX, tree.residues("as_long_as_gate"))


def _prevention_gated_match(tree: ConceptTree) -> bool:
    return _oracle_says(tree, _PREVENTED_DAMAGE_TO_RX)


# (3) Fumble → voltron_makers. "Gain control of all Auras and Equipment that
# were attached to it, then attach them to another creature" (CR 701.3a) —
# v0.86.0 parsed the tail as an ``Attach`` (attachment ParentTarget, target
# another creature) the lane's sibling-gear arm read; v0.94.0 parks it as
# ``Unimplemented(name='plural_attachment_anaphor')`` "attach them to another
# creature". The residue names no gear, so the match takes the gear from the
# sibling ``GainControlAll``'s own Aura/Equipment filter (structural). Helm of
# Kaldra carries the same residue ("Attach those Equipment to it") but no
# GainControlAll — the lane's Unimplemented-attach-gear arm already serves it.
_ATTACH_ANAPHOR_RX = re.compile(r"\battach them to another creature\b", re.IGNORECASE)


def _plural_attach_anaphor_gap(tree: ConceptTree) -> bool:
    # The anaphor residue carrying THIS "attach them" clause (CONTEXT.md "Gap
    # predicate"), so a phase fix to it reads RETIRE-READY on its own.
    return _says(_ATTACH_ANAPHOR_RX, tree.residues("plural_attachment_anaphor"))


# Phase v0.104.0 parks Fumble's "gain control of all Auras and Equipment that
# were attached to it" too, as an ``attached_to_qualifier`` residue: the match
# reads the anaphor clause's words, and the gain-control half as that residue's
# presence (its name, not its words).
def _plural_attach_anaphor_match(tree: ConceptTree) -> bool:
    return _oracle_says(tree, _ATTACH_ANAPHOR_RX) and any(
        residue_is(n, "attached_to_qualifier")
        or (
            tag_of(n) == "GainControlAll"
            and {s.lower() for s in filter_subtypes(getattr(n, "target", None))}
            & _VOLTRON_SUBTYPES
        )
        for n in tree.iter_typed()
    )


# ── Burning of Xinye → mass_land_denial ──────────────────────────────────────
# "You destroy four lands you control, then target opponent destroys four lands
# they control." Phase v0.94.0 parks both clauses as
# ``Unimplemented(unparsed_verb_arguments)`` residues (a player-directed destroy
# with a count), so no DestroyAll reaches the mass_land_denial read. Four lands
# of the targeted opponent's is the Commander Brackets' "four or more lands per
# player"; its rulings confirm "the targeted opponent destroys four lands they
# control (all at the same time)". Not prior serving (the retired deck_stats
# regex missed it): a bracket FAIL Dan's 2026-10-08 review asked to restore.
_XINYE_RX = re.compile(
    r"\bopponent destroys (?:four|five|six|\d+) lands\b", re.IGNORECASE
)


# ── Thoughtcutter Agent → hand_disruption ────────────────────────────────────
# "Target player loses 1 life and reveals their hand." Phase v0.118.0 parks the
# whole effect, subject peeled, as ``unparsed_verb_arguments`` ("lose 1 life and
# reveals their hand"); recovery reads the first verb (the life loss), and the
# hand reveal (CR 701.20a: a revealed card is shown to all players) rides the
# second.
_SECOND_VERB_REVEAL_HAND_RX = re.compile(
    r"\band reveals? (?:their|his or her) hand\b", re.IGNORECASE
)


def _second_verb_reveal_hand_gap(tree: ConceptTree) -> bool:
    return _says(_SECOND_VERB_REVEAL_HAND_RX, tree.residues("unparsed_verb_arguments"))


def _xinye_gap(tree: ConceptTree) -> bool:
    return _says(_XINYE_RX, tree.residues("unparsed_verb_arguments"))


def _xinye_match(tree: ConceptTree) -> bool:
    return _says(_XINYE_RX, tree.residues("unparsed_verb_arguments"))


# ── Global Ruin → mass_land_denial ───────────────────────────────────────────
# "Each player chooses from the lands they control a land of each basic land
# type, then sacrifices the rest." Phase v0.94.0 parses the sacrifice as one
# tracked permanent (``Sacrifice{target: TrackedSet, count: Fixed 1}`` after a
# ``TargetOnly(Any)``) — a wrong typed node, not a residue — so the land
# sacrifice never reaches the read. Its ruling: "You sacrifice all lands other
# than the chosen ones" — at most five lands kept per player. Not prior serving
# either (the retired regex missed it); Dan's 2026-10-08 review.
_GLOBAL_RUIN_RX = re.compile(
    r"chooses from the lands they control[^.]*then sacrifices the rest", re.IGNORECASE
)


def _tracked_set_sacrifice_gap(tree: ConceptTree) -> bool:
    sacrifices = [n for n in tree.iter_typed() if tag_of(n) == "Sacrifice"]
    return bool(sacrifices) and all(
        tag_of(getattr(n, "target", None)) == "TrackedSet" for n in sacrifices
    )


def _global_ruin_match(tree: ConceptTree) -> bool:
    return bool(_GLOBAL_RUIN_RX.search(tree.oracle or ""))


# ── Naked Singularity, Reality Twist → mass_land_denial ──────────────────────
# "If tapped for mana, Plains produce {R}, Islands produce {G}, Swamps produce
# {W}, Mountains produce {U}, and Forests produce {B} instead of any other type."
# Phase v0.133.0 types a ``ProduceMana`` replacement scoped ``TappedForMana`` with
# no ``valid_card`` and no ``mana_modification``: the lands and the mana are both
# dropped, so the mana-change read (Contamination's ``ReplaceWith`` over lands)
# never sees one. Every basic land type made to produce another colour is the
# Commander Brackets' "change what mana is produced by four or more lands per
# player". Dan's 2026-11-30 comparison with Moxfield's list.
_BASIC_TYPES_PRODUCE_RX = re.compile(
    r"\bif tapped for mana, plains produce \{[WUBRG]\}", re.IGNORECASE
)


def _dropped_mana_change_gap(tree: ConceptTree) -> bool:
    return any(
        replacement_event_tag(unit.node) == "ProduceMana"
        and getattr(unit.node, "valid_card", None) is None
        and tag_of(getattr(unit.node, "mana_modification", None)) is None
        for unit in tree.iter_units("replacement")
    )


def _basic_types_produce_match(tree: ConceptTree) -> bool:
    return bool(_BASIC_TYPES_PRODUCE_RX.search(tree.oracle or ""))


# An opponent sacrifice whose player phase drops → edict_makers/opponents (and,
# through the served ident ``removal_tutors.removal_edict_answers`` reads, the
# type-scoped edict presets).
# Papalymo Totolymo's "Each opponent who lost life this turn sacrifices a creature
# with the greatest power …" and Variable Solutions' "If X is 2, each opponent
# sacrifices an artifact" parse as a ``Sacrifice`` of a typed permanent that names
# no player at all — the shape of a sacrifice you make yourself.
_OPPONENT_SACRIFICE_RX = re.compile(
    r"\beach opponent (?:who [^.,]*? )?sacrifices an? "
    r"(?:artifact|creature|enchantment|land|planeswalker|permanent)\b",
    re.IGNORECASE,
)


def _sacrifice_actor_dropped_gap(tree: ConceptTree) -> bool:
    """A sacrifice naming no player (``sacrifice_names_no_player``), and no
    sacrifice naming another player."""
    actorless = named = False
    for unit in tree.iter_units():
        for c in unit.effects:
            if c.concept != "sacrifice":
                continue
            if sacrifice_names_no_player(unit.node, c.node):
                actorless = True
            elif filter_controller(effect_filter(c.node)) != "You" or (
                effect_owner_player_scope(unit.node, c.node) is not None
            ):
                named = True
    return actorless and not named


# ── board_protection / pillowfort parse failures (roles.protects, ADR-0051) ──
# Prior serving: ``roles.protects`` read these off the oracle text (its retired
# ``_PROTECT_GRANT`` / ``_PROTECT_SAVE`` / ``_PROTECT_DETER`` regexes) until it
# became a view over these keys. Each card's protective clause is parked as a
# residue or a hollow static def, so no node reaches the structural reads
# (``crosswalk.protection.protective_grant_recipients`` / ``protective_saves`` /
# ``attack_deterrent``). Each row's gap and match are module-level defs (the
# ledger tests read their names and ASTs) over one shared read,
# :func:`_parked_says`.

# A protective keyword given to something (CR 702.11 hexproof, 702.18 shroud,
# 702.12 indestructible, 702.21 ward, 702.16 protection, 702.89a umbra armor) …
# A negated verb ("as though it didn't have shroud", "if it doesn't have an
# indestructible counter") strips or checks protection, never grants it — the
# shapes phase v0.104.0 newly parks (Autumn Willow, Detection Tower, Risona).
_PARKED_GRANT_RX = re.compile(
    r"(?<!n't )(?<!not )\b(?:gains?|have|has)\b[^.]*\b"
    r"(?:hexproof|indestructible|shroud|ward|"
    r"protection from|umbra armor)\b",
    re.IGNORECASE,
)
# … but not to the card itself ("~ has hexproof", "it has hexproof" — Slippery
# Scoundrel's hollow static: self-protection, not protection of your board).
_PARKED_SELF_GRANT_RX = re.compile(
    r"(?:~|\bit|\bthis (?:creature|permanent|artifact|enchantment)) (?:has|gains?)\b",
    re.IGNORECASE,
)


def _parked_says(
    tree: ConceptTree,
    rx: re.Pattern[str],
    *,
    veto: re.Pattern[str] | None = None,
    emblems: bool = False,
) -> bool:
    """Whether a parked text — a residue or a hollow static def, and with
    ``emblems`` an emblem's unparsed static — says ``rx`` (and not ``veto``)."""
    texts = [*tree.residues(), *tree.hollow_statics()]
    if emblems:
        texts.extend(tree.hollow_emblem_statics())
    return any(rx.search(t) and not (veto and veto.search(t)) for t in texts)


def _parked_grant_gap(tree: ConceptTree) -> bool:
    return _parked_says(tree, _PARKED_GRANT_RX, veto=_PARKED_SELF_GRANT_RX)


def _parked_grant_match(tree: ConceptTree) -> bool:
    return _parked_says(tree, _PARKED_GRANT_RX, veto=_PARKED_SELF_GRANT_RX)


# A damage-prevention shield (CR 615.1) around you, your creatures or a chosen
# creature — not around the card itself ("dealt to ~": Phyrexian Vindicator).
_PARKED_PREVENTION_RX = re.compile(
    r"\bprevent\b.*\b(?:dealt|deal(?: combat)? damage) to (?:you|creatures you "
    r"control|that creature)\b|\b(?:dealt|deal(?: combat)? damage) to (?:you|"
    r"creatures you control|that creature)\b.*\bprevent\b",
    re.IGNORECASE,
)


def _parked_prevention_gap(tree: ConceptTree) -> bool:
    return _parked_says(tree, _PARKED_PREVENTION_RX, emblems=True)


def _parked_prevention_match(tree: ConceptTree) -> bool:
    return _parked_says(tree, _PARKED_PREVENTION_RX, emblems=True)


# An attack restriction that protects you (CR 508.1c): "can't attack you", or a
# limit on how many creatures can attack you.
_PARKED_ATTACK_YOU_RX = re.compile(
    r"\bcan't attack you\b|\bno more than \w+ creatures? can attack you\b",
    re.IGNORECASE,
)


def _parked_attack_you_gap(tree: ConceptTree) -> bool:
    return _parked_says(tree, _PARKED_ATTACK_YOU_RX)


def _parked_attack_you_match(tree: ConceptTree) -> bool:
    return _parked_says(tree, _PARKED_ATTACK_YOU_RX)


# A granted "Unattach ~: Prevent all combat damage that would be dealt to ~"
# (Blinding Powder: "Equipped creature has 'Unattach Blinding Powder: Prevent all
# combat damage that would be dealt to this creature this turn'"). Inside the
# granted ability "~" is the equipped creature, so this is a shield for it.
_GRANTED_UNATTACH_PREVENTION_RX = re.compile(
    r"\bUnattach ~: Prevent all (?:combat )?damage that would be dealt to ~",
    re.IGNORECASE,
)


def _granted_unattach_prevention_gap(tree: ConceptTree) -> bool:
    return _says(_GRANTED_UNATTACH_PREVENTION_RX, tree.residues())


def _granted_unattach_prevention_match(tree: ConceptTree) -> bool:
    return _says(_GRANTED_UNATTACH_PREVENTION_RX, tree.residues())


# A redirect of a spell or ability on the stack (CR 115.7) parked as a residue
# (Emissary of Grudges: "Choose new targets for target spell or ability if it's
# controlled by the chosen player and if it targets you or a permanent you
# control").
_PARKED_REDIRECT_RX = re.compile(
    r"\b(?:choose new targets for|change the targets? of) target spell or ability\b",
    re.IGNORECASE,
)


def _parked_redirect_gap(tree: ConceptTree) -> bool:
    return _says(_PARKED_REDIRECT_RX, tree.residues())


def _parked_redirect_match(tree: ConceptTree) -> bool:
    return _says(_PARKED_REDIRECT_RX, tree.residues())


# Dropped clauses (no node, no residue): Assault Suit's "Equipped creature … can't
# attack you or planeswalkers you control" (its static keeps the +2/+2 and haste),
# and Nick Fury, Spymaster's "It enters tapped and attacking and gains
# indestructible until end of turn" (the put-onto-the-battlefield keeps no grant).
_EQUIPPED_CANT_ATTACK_YOU_RX = re.compile(
    r"\b(?:Equipped|Enchanted) creature [^.]*\bcan't attack you\b", re.IGNORECASE
)
_ENTERS_AND_GAINS_PROTECTION_RX = re.compile(
    r"\bonto the battlefield\. It enters [^.]*\band gains "
    r"(?:hexproof|indestructible|shroud)\b",
    re.IGNORECASE,
)


def _no_attack_restriction_gap(tree: ConceptTree) -> bool:
    return not tree.has_static_mode("CantAttack", "CantAttackOrBlock")


def _equipped_cant_attack_you_match(tree: ConceptTree) -> bool:
    return bool(_EQUIPPED_CANT_ATTACK_YOU_RX.search(tree.oracle or ""))


def _no_protective_grant_gap(tree: ConceptTree) -> bool:
    return not _has_protective_keyword_node(tree)


def _enters_and_gains_protection_match(tree: ConceptTree) -> bool:
    return bool(_ENTERS_AND_GAINS_PROTECTION_RX.search(tree.oracle or ""))


# Sokrates, Athenian Teacher: "{T}: Until end of turn, target creature gains 'If
# this creature would deal combat damage to a player, prevent that damage. …'" —
# a granted prevention shield that neutralises an attacker (CR 615.1), which phase
# v0.94.0 misparses as a ``CreateToken`` replacement with a ``Half`` quantity
# modification. The gap is that wrong node; the match its own description.
_GRANTED_COMBAT_PREVENTION_RX = re.compile(
    r"gains \"if ~ would deal combat damage to a player, prevent that damage",
    re.IGNORECASE,
)


def _create_token_prevention_nodes(tree: ConceptTree) -> list[str]:
    return [
        getattr(n, "description", "") or ""
        for n in tree.iter_typed()
        if getattr(n, "event", None) == "CreateToken"
    ]


def _misparsed_granted_prevention_gap(tree: ConceptTree) -> bool:
    return _says(_GRANTED_COMBAT_PREVENTION_RX, _create_token_prevention_nodes(tree))


def _misparsed_granted_prevention_match(tree: ConceptTree) -> bool:
    return _says(_GRANTED_COMBAT_PREVENTION_RX, _create_token_prevention_nodes(tree))


# ── Akiri, Fearless Voyager / Dauntless Bodyguard → board_protection ─────────────
# Each grants indestructible to a creature of yours that an UNPARSED clause picks,
# so phase has nothing to bind "that creature" / "the chosen creature" to: Akiri's
# "{W}: You may unattach an Equipment from a creature you control. If you do, tap
# that creature and it gains indestructible until end of turn" binds the grant to
# Akiri itself (``affected: SelfRef``); Dauntless Bodyguard's "As this creature
# enters, choose another creature you control" leaves its "Sacrifice this
# creature: The chosen creature gains indestructible" an unresolvable
# ``ParentTarget``. Its rulings confirm the chosen creature is protected ("Players
# can't respond to your choice of which creature it's protecting"). The gap is the
# residue carrying the unparsed choice; the match also asks for the protective
# grant (Tyrannical Pitlord parks the same choice to sacrifice it).
_UNATTACH_CHOICE_RX = re.compile(
    r"\bunattach an Equipment from a creature you control\b", re.IGNORECASE
)
_CHOSEN_CREATURE_RX = re.compile(
    r"\bchoose another creature you control\b", re.IGNORECASE
)


def _has_protective_keyword_node(tree: ConceptTree) -> bool:
    """Whether ANY protective keyword grant node exists, whoever phase binds it
    to. Not ``protective_grant_recipients``: these rows exist because the
    recipient is unresolvable (Akiri's grant binds to itself, Dauntless
    Bodyguard's to nothing), so the protection read finds nothing here by
    design — the question is whether the clause's grant node is present."""
    return any(protective_keyword(n) for n in tree.iter_typed())


def _unattach_choice_gap(tree: ConceptTree) -> bool:
    return _says(_UNATTACH_CHOICE_RX, tree.residues())


def _unattach_choice_match(tree: ConceptTree) -> bool:
    return _says(_UNATTACH_CHOICE_RX, tree.residues()) and _has_protective_keyword_node(
        tree
    )


def _chosen_creature_gap(tree: ConceptTree) -> bool:
    return _says(_CHOSEN_CREATURE_RX, tree.residues())


def _chosen_creature_match(tree: ConceptTree) -> bool:
    return _says(_CHOSEN_CREATURE_RX, tree.residues()) and _has_protective_keyword_node(
        tree
    )


# ══ Phase v0.104.0 fail-closed residues ══════════════════════════════════════
# Phase v0.104.0 stops guessing at clauses it can't fully represent (an
# intervening-if, a qualified counter tail, a granted ability's back-reference to
# its granter, a keyword condition) and parks the whole effect as an
# ``Unimplemented`` residue named for the shape (phase #9392 "intervening-if
# fail-closed" and kin). Through v0.94.0 each clause parsed with its condition,
# qualifier or reference dropped, which served the key; each row restores that
# serving. A row's gap is the residue of its class that carries the row's own
# clause; its match is the same words over the oracle unless noted. One section
# per residue class below, and the rows sit in ``BRIDGES`` in the same order.

# ``Unimplemented`` node counts per residue class in phase v0.104.0's card-data —
# the corpus each row's census is measured against.
_V0_104_RESIDUE_TOTALS = {
    "unparsed_condition": 216,
    "target_has_unknown_keyword_condition": 5,
    "put_counter_tail": 61,
    "unparsed_verb_arguments": 714,
    "perpetual_modify_pt": 41,
    "granter_reference_unreached": 20,
    "unrecognized_clause_head": 1036,
    "additional_phase": 1,
    "emblem_creation": 12,
    "unknown": 541,
}

# The card's reference to itself. A residue writes it "~"; the oracle spells the
# name out ("Johan") or says "this creature" / "this card". The capitalised name
# words match case-SENSITIVELY, so "it" / "target creature" never pass for the
# card itself. ``~`` is a non-word character, so ``(?!\w)`` stands in for ``\b``.
_SELF_REF = (
    r"(?:~(?!\w)|this (?:creature|card)\b"
    r"|(?-i:[A-Z][\w'-]*(?: [A-Z][\w'-]*){0,3}))"
)


def _residue_todo(shape: str, residue: str) -> str:
    return (
        "upstream phase-rs regression (v0.94.0 → v0.104.0, report candidate — "
        f"Dan posts): {shape} fails closed into Unimplemented({residue}) — "
        "retires on the phase bump that parses it"
    )


def _oracle_match(rx: re.Pattern[str]) -> Callable[[ConceptTree], bool]:
    """The match most fail-closed rows share: the clause's words in the oracle."""

    def match(tree: ConceptTree) -> bool:
        return _oracle_says(tree, rx)

    return match


def _with_crime_twin(bridge: Bridge) -> tuple[Bridge, Bridge]:
    """A removal-family row and its twin emitting ``crime_makers|you|``, for a
    row each of whose cards' text targets the permanent it removes or a player
    who can be an opponent (CR 700.13: a crime; ``links.labels.commits_a_crime``
    reads the same from the links): one gap, one match, one retirement. Where
    the links also read a crime of the card, the twin's signal folds into the
    lane's (``bridge_signals``)."""
    return (
        bridge,
        replace(
            bridge,
            bridge_id=f"{bridge.bridge_id}_crime",
            key=signal_keys.CRIME_MAKERS,
            scope="you",
            subject="",
        ),
    )


def _residue_row(
    bridge_id: str,
    key: str,
    residue: str | tuple[str, ...],
    shape: str,
    pins: tuple[str, ...],
    gap: Callable[[ConceptTree], bool],
    match: Callable[[ConceptTree], bool],
    *,
    hits: int,
    scope: str = "you",
    subject: str = "",
) -> Bridge:
    """One phase v0.104.0 fail-closed row: ``shape`` parked as ``residue`` (or
    one of several residue classes, the census counting them together)."""
    residues = (residue,) if isinstance(residue, str) else residue
    names = " + ".join(residues)
    total = sum(_V0_104_RESIDUE_TOTALS[r] for r in residues)
    return Bridge(
        bridge_id=bridge_id,
        key=key,
        kind="upstream_parse_failure",
        todo=_residue_todo(shape, names),
        census=(
            f"{hits} hit{'' if hits == 1 else 's'} / "
            f"{total} {names} residues corpus-wide "
            f"({', '.join(pins)}), phase v0.104.0, 2026-10-09"
        ),
        pins=pins,
        gap=gap,
        match=match,
        scope=scope,
        subject=subject,
    )


# ── unparsed_condition: an intervening-if (CR 603.4) ─────────────────────────
# Tetsuo, Imperial Champion's attack trigger gate "if it's equipped" (two keys:
# voltron_matters and direct_damage).
_TETSUO_RX = re.compile(r"\bif it's equipped\b", re.IGNORECASE)


def _tetsuo_gap(tree: ConceptTree) -> bool:
    return _says(_TETSUO_RX, tree.residues("unparsed_condition"))


# Ochre Jelly's Split "if it had two or more +1/+1 counters on it, create a token
# that's a copy of it" (plus_one_matters), and with Fyndhorn Druid's "if it was
# blocked this turn, you gain 4 life" a dies trigger's payload
# (self_death_payoff).
_SPLIT_COPY = (
    r"if it had two or more \+1/\+1 counters on it, create a token that's a "
    r"copy of it"
)
_SPLIT_COPY_RX = re.compile(rf"\b{_SPLIT_COPY}\b", re.IGNORECASE)
_DIES_PAYLOAD_RX = re.compile(
    rf"\b(?:{_SPLIT_COPY}|if it was blocked this turn, you gain \d+ life)\b",
    re.IGNORECASE,
)


def _split_copy_gap(tree: ConceptTree) -> bool:
    return _says(_SPLIT_COPY_RX, tree.residues("unparsed_condition"))


def _dies_payload_gap(tree: ConceptTree) -> bool:
    return _says(_DIES_PAYLOAD_RX, tree.residues("unparsed_condition"))


# Darigaaz Reincarnated's upkeep "if this card is exiled with an egg counter on
# it, remove an egg counter from it. Then if this card has no egg counters on it,
# return it to the battlefield" → named_counter_misc (the grammar reads the egg
# counter's removal as no verb of its own; the return recovers, so dies_recursion
# reads it).
_EGG_COUNTER_RX = re.compile(
    r"\bif this card is exiled with an egg counter on it, remove an egg counter\b",
    re.IGNORECASE,
)


def _egg_counter_gap(tree: ConceptTree) -> bool:
    return _says(_EGG_COUNTER_RX, tree.residues("unparsed_condition"))


# A combat-keyed pump → combat_trigger_boost: Septic Rats', Sickle Dancer's attack
# self-pump (Proft's Eidetic Memory's begin-combat counters also match; recovery
# serves that one).
_COMBAT_PUMP_RX = re.compile(
    r"\bif (?:defending player is poisoned, it"
    rf"|your team controls another Warrior, {_SELF_REF}) gets \+1/\+1 until "
    r"end of turn\b"
    r"|\bif you've drawn more than one card this turn, put X \+1/\+1 counters on "
    r"target creature you control\b",
    re.IGNORECASE,
)


def _combat_pump_gap(tree: ConceptTree) -> bool:
    return _says(_COMBAT_PUMP_RX, tree.residues("unparsed_condition"))


# Spiritual Sanctuary → lifegain_makers.
_PLAINS_LIFEGAIN_RX = re.compile(
    r"\bif that player controls a Plains, they gain 1 life\b", re.IGNORECASE
)


def _plains_lifegain_gap(tree: ConceptTree) -> bool:
    return _says(_PLAINS_LIFEGAIN_RX, tree.residues("unparsed_condition"))


# A conditional "gets +N/+N until end of turn" → effect_boost when it lands on a
# creature other than the card (Alex Wilder's "it gets +2/+0 and gains haste until
# end of turn": the creature that entered), self_boost when on the card itself
# (Sickle Dancer's "this creature gets +1/+1" — ADR-0065, Dan's ruling 2026-11-25:
# a card whose pump lands only on itself boosts no other creature).
_PUMP_CONDITION_RX = re.compile(
    r"\bgets \+\d+/\+\d+ (?:and gains \w+ )?until end of turn\b", re.IGNORECASE
)
_SELF_PUMP_CONDITION_RX = re.compile(
    rf"{_SELF_REF} gets \+\d+/\+\d+ (?:and gains \w+ )?until end of turn\b",
    re.IGNORECASE,
)


def _pump_condition_gap(tree: ConceptTree) -> bool:
    return any(
        _PUMP_CONDITION_RX.search(t) and not _SELF_PUMP_CONDITION_RX.search(t)
        for t in tree.residues("unparsed_condition")
    )


def _self_pump_condition_gap(tree: ConceptTree) -> bool:
    return _says(_SELF_PUMP_CONDITION_RX, tree.residues("unparsed_condition"))


# A conditional CopySpell → spell_copy_makers: "copy that spell (or ability)" /
# "copy the spell" / "copy that ability" / "copy those cards" / "copy the other"
# (v0.94.0 emitted CopySpell for each; spellcast_matters returns with it through
# the lanes' spell-copy cross-open). The row stands down where a copy_spell effect
# already serves the card: recovery reads Unbound Flourishing's clause, and its
# compound-clause split reads Beamsplitter Mage's and Exterminator Magmarch's later
# "copy that spell".
_COPY_SPELL_CONDITION_RX = re.compile(
    r"\bcopy (?:that spell(?: or ability)?|the spell|that ability|those cards"
    r"|the other)\b",
    re.IGNORECASE,
)


def _copy_spell_condition_gap(tree: ConceptTree) -> bool:
    return not (
        tree.has_effect("copy_spell") or tree.has_effect("copy_ability")
    ) and _says(_COPY_SPELL_CONDITION_RX, tree.residues("unparsed_condition"))


# Wakka, Devoted Guardian's go-wide counter spread → type_matters (Warrior).
# Through v0.94.0 the PutCounterAll over "each other creature you control" fired
# creatures_matter, which opens the CLASS tribe Warrior behind the go-wide gate
# (lanes._type_matters_go_wide). Subject-fixed, so the match also needs the card
# to be a Warrior.
_GO_WIDE_COUNTERS_RX = re.compile(
    r"\bput a \+1/\+1 counter on each other creature you control\b", re.IGNORECASE
)


def _go_wide_counters_gap(tree: ConceptTree) -> bool:
    return _says(_GO_WIDE_COUNTERS_RX, tree.residues("unparsed_condition"))


def _go_wide_counters_warrior_match(tree: ConceptTree) -> bool:
    return "Warrior" in tree.card_subtypes and _oracle_says(tree, _GO_WIDE_COUNTERS_RX)


# A conditional alt-win / alt-loss → win_lose_game: Ramses "if they were attacked
# this turn by an Assassin you controlled, you win the game"; Vessel of the
# All-Consuming "if it has dealt 10 or more damage to that player this turn, they
# lose the game" (recovery serves Vessel). Kept to these two shapes so the
# Un-card alt-wins (Topdeck the Halls, Now I Know My ABC's, Platinum Persecutor)
# stay out.
_ALT_WIN_RX = re.compile(
    r"\b(?:if they were attacked this turn by an? \w+ you controlled, you win"
    r"|if it has dealt \d+ or more damage to that player this turn, they lose)"
    r" the game\b",
    re.IGNORECASE,
)


def _alt_win_gap(tree: ConceptTree) -> bool:
    return _says(_ALT_WIN_RX, tree.residues("unparsed_condition"))


# The second-verb rows. The recovery stage splits a compound clause into its
# instructions (``recovery.recover_concepts``), so a row here is a later verb the
# grammar doesn't tag. Might Makes Right's "gain control of target creature an
# opponent controls until end of turn. Untap that creature. It gains haste until
# end of turn" → keyword_grant_target (the gain control and untap recover; the
# haste grant has no verb token).
_THREATEN_HASTE_RX = re.compile(
    r"\bgain control of target creature an opponent controls until end of turn\. "
    r"Untap that creature\. It gains haste\b",
    re.IGNORECASE,
)


def _threaten_haste_gap(tree: ConceptTree) -> bool:
    return _says(_THREATEN_HASTE_RX, tree.residues("unparsed_condition"))


# ── target_has_unknown_keyword_condition: a counter condition on a target ────
# Bring Low's "If that creature has a +1/+1 counter on it, ~ deals 5 damage to it
# instead", and Hadana's Climb's "if that creature has three or more +1/+1
# counters on it, transform ~" (both plus_one_matters).
_BRING_LOW_RX = re.compile(
    r"\bif that creature has a \+1/\+1 counter on it\b", re.IGNORECASE
)
_COUNTER_THRESHOLD_RX = re.compile(
    r"\bif that creature has three or more \+1/\+1 counters on it, transform\b",
    re.IGNORECASE,
)


def _bring_low_gap(tree: ConceptTree) -> bool:
    return _says(_BRING_LOW_RX, tree.residues("target_has_unknown_keyword_condition"))


def _counter_threshold_gap(tree: ConceptTree) -> bool:
    return _says(
        _COUNTER_THRESHOLD_RX, tree.residues("target_has_unknown_keyword_condition")
    )


# ── put_counter_tail ─────────────────────────────────────────────────────────
# Sigurd, Jarl of Ravensthorpe's boast "put a lore counter on target Saga you
# control or remove one from it" → saga_matters.
_LORE_SAGA_RX = re.compile(
    r"\bput a lore counter on target saga you control or remove one from it\b",
    re.IGNORECASE,
)


def _lore_saga_gap(tree: ConceptTree) -> bool:
    return _says(_LORE_SAGA_RX, tree.residues("put_counter_tail"))


# ── unparsed_verb_arguments ──────────────────────────────────────────────────
# Trail of Mystery's "Whenever a permanent you control is turned face up, if it's
# a creature, it gets +2/+2 until end of turn" → effect_boost.
_FACE_UP_PUMP_RX = re.compile(
    r"\bif it's a creature, it gets \+\d+/\+\d+ until end of turn\b",
    re.IGNORECASE,
)


def _face_up_pump_gap(tree: ConceptTree) -> bool:
    return _says(_FACE_UP_PUMP_RX, tree.residues("unparsed_verb_arguments"))


# ── perpetual_modify_pt: Alchemy's "perpetually gets" ────────────────────────
# (The combat-frame perpetual pump row — By Elspeth's Command's begin-combat "Up
# to one target Soldier perpetually gets +1/+1", Hurkyl's Prodigy's attack "~
# can't be blocked this turn and it perpetually gets +2/+0" → combat_trigger_boost
# — retired 2026-11-25: ``misparsed_shapes``' perpetual-pump row writes both as
# phase's ``ApplyPerpetual`` change, which ``crosswalk.perpetual`` reads as the
# pump it is.)
# A counted perpetual pump → scaling_pump: Gyox's "Those duplicates perpetually
# get +X/+X", Mycoid Resurrection's "… perpetually gets +X/+X, where X is the
# number of permanent cards in your graveyard". Bounded to the two subjects that
# served scaling_pump at v0.94.0 (Arvad, Golden Sidekick and Thorna and Twigtooth
# carry the same residue but never had the key).
_PERPETUAL_X_PUMP_RX = re.compile(
    r"\b(?:those duplicates|each creature card in your graveyard) perpetually "
    r"gets? \+X/\+X\b",
    re.IGNORECASE,
)


def _perpetual_x_pump_gap(tree: ConceptTree) -> bool:
    return _says(_PERPETUAL_X_PUMP_RX, tree.residues("perpetual_modify_pt"))


# ── granter_reference_unreached: a granted ability naming its granter ────────
# Johan's begin-combat "you may have ~ gain "~ can't attack" until end of combat"
# → wants_cloning.
_JOHAN_RX = re.compile(
    rf"\bat the beginning of combat on your turn, you may have {_SELF_REF} gain "
    rf"\"{_SELF_REF} can't attack\"",
    re.IGNORECASE,
)


def _johan_gap(tree: ConceptTree) -> bool:
    return _says(_JOHAN_RX, tree.residues("granter_reference_unreached"))


# ── unknown: a static phase parks whole ─────────────────────────────────────
# Arcade Gannon's "you may cast an artifact or Human spell from your graveyard"
# → type_matters|Human. The recovery stage reads the cast permission
# (``cast_from_zone``), but a creature type is no clause mark, so the Human half
# rides here; the row carries the subject.
_ARTIFACT_OR_HUMAN_CAST_RX = re.compile(
    r"\bcast an artifact or Human spell from your graveyard\b", re.IGNORECASE
)


def _artifact_or_human_cast_gap(tree: ConceptTree) -> bool:
    return _says(_ARTIFACT_OR_HUMAN_CAST_RX, tree.residues("unknown"))


# ── an Unknown trigger mode ──────────────────────────────────────────────────
# Hero of Bretagard's and Ranar the Ever-Watchful's "Whenever one or more cards
# are put into exile from your hand or a spell or ability you control exiles one
# or more permanents from the battlefield" → exile_matters. Through phase v0.94.0
# a ``ChangesZone`` Hand→Exile watcher; phase v0.104.0 reads the compound event
# as an ``Unknown`` mode, the phrase only in the mode's own text.
_EXILE_FROM_HAND_RX = re.compile(
    r"\bcards are put into exile from your hand\b", re.IGNORECASE
)


def _exile_from_hand_gap(tree: ConceptTree) -> bool:
    return _says(_EXILE_FROM_HAND_RX, tree.unknown_trigger_modes())


# ── Unknown trigger modes and dropped modes ──────────────────────────────────
# Phase v0.104.0 reads three payoff events as ``Unknown`` modes, the event only
# in the mode's own text: Nicanzil, Current Conductor's "Whenever a creature you
# control explores a land card / a nonland card" (explore_matters, CR 701.44a),
# Dream Devourer's "Whenever you foretell a card" (foretell_matters, CR
# 702.143a), and The Fourth Doctor's reflexive "When you do, create a Food
# token" (CR 603.12), whose ``Unknown`` mode keeps only "when you do" and no
# ``execute`` at all, so the Food (CR 111.10b) is gone (food_makers). You Find a
# Cursed Idol's third mode keeps its Treasure and drops "and venture into the
# dungeon" (CR 701.49a) without a trace — venture_makers.
_EXPLORES_RX = re.compile(
    r"\bwhenever a creature you control explores\b", re.IGNORECASE
)
_FORETELL_EVENT_RX = re.compile(r"\bwhenever you foretell\b", re.IGNORECASE)
_WHEN_YOU_DO_RX = re.compile(r"^when you do$", re.IGNORECASE)
_REFLEXIVE_FOOD_RX = re.compile(r"\bwhen you do, create a food token\b", re.IGNORECASE)
_TREASURE_AND_VENTURE_RX = re.compile(
    r"\bcreate a treasure token and venture into the dungeon\b", re.IGNORECASE
)


def _explore_event_gap(tree: ConceptTree) -> bool:
    return _says(_EXPLORES_RX, tree.unknown_trigger_modes())


def _foretell_event_gap(tree: ConceptTree) -> bool:
    return _says(_FORETELL_EVENT_RX, tree.unknown_trigger_modes())


def _reflexive_food_gap(tree: ConceptTree) -> bool:
    return _says(_WHEN_YOU_DO_RX, tree.unknown_trigger_modes())


def _modal_venture_gap(tree: ConceptTree) -> bool:
    return not tree.has_typed("VentureIntoDungeon", "TakeTheInitiative")


# ── a hollow graveyard cast permission ──────────────────────────────────────
# Glimpse the Cosmos's "As long as you control a Giant, you may cast this card
# from your graveyard by paying {U} rather than paying its mana cost" →
# permanent_recast and self_recurring. Through phase v0.94.0 a typed
# ``GraveyardCastPermission`` static (Hogaak's still is); phase v0.104.0 builds
# a hollow ``Continuous`` def, the permission only in its description.
_HOLLOW_GRAVEYARD_CAST_RX = re.compile(
    r"\byou may cast this card from your graveyard\b", re.IGNORECASE
)


def _hollow_graveyard_cast_gap(tree: ConceptTree) -> bool:
    return not tree.has_static_mode("GraveyardCastPermission") and _says(
        _HOLLOW_GRAVEYARD_CAST_RX, tree.hollow_statics()
    )


# ── unrecognized_clause_head ─────────────────────────────────────────────────
# Dúnedain Rangers' "if you don't control a Ring-bearer, the Ring tempts you" →
# ring_tempters.
_RING_TEMPT_RX = re.compile(
    r"\bif you don't control a ring-bearer, the ring tempts you\b", re.IGNORECASE
)


def _ring_tempt_gap(tree: ConceptTree) -> bool:
    return _says(_RING_TEMPT_RX, tree.residues("unrecognized_clause_head"))


# ── additional_phase / emblem_creation ───────────────────────────────────────
# "…, and after this phase, there is an additional combat phase" (an added phase,
# CR 500.8) → extra_combats: Lightning Runner's attack trigger (additional_phase)
# and Zariel, Archduke of Avernus's emblem (emblem_creation). A second-verb row:
# the recovery stage names the clause by its untap.
_ADDITIONAL_COMBAT_RX = re.compile(
    r"\bafter this phase, there is an additional combat phase\b", re.IGNORECASE
)


def _additional_combat_gap(tree: ConceptTree) -> bool:
    return _says(
        _ADDITIONAL_COMBAT_RX,
        (*tree.residues("additional_phase"), *tree.residues("emblem_creation")),
    )


BRIDGES: dict[str, Bridge] = {
    b.bridge_id: b
    for b in (
        Bridge(
            bridge_id="protective_grant_parse_failure",
            key="board_protection",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): each pin's "
                "protective grant to another permanent parks as an Unimplemented "
                "residue or a hollow static def (Darksteel Garrison's 'Fortified "
                "land has indestructible', Umbra Mystic's 'Auras attached to "
                "permanents you control have umbra armor', Guardian Beast's 'they "
                "have indestructible') — retires per card as phase parses each "
                "into an AddKeyword"
            ),
            census=(
                "9 hits / 1,944 residues + the hollow static defs of the legal "
                "corpus (the 7 pins, Better Offer, and Thorin Oakenshield, whose "
                "other ward grant the structural read already serves), MTGJSON "
                "2026-09-22 @ phase v0.94.0, 2026-10-08"
            ),
            pins=(
                "Darksteel Garrison",
                "Guardian Beast",
                "Outmuscle",
                # Umbra Mystic graduated (2026-11-02): ``misparsed_shapes``
                # writes its grant as a TotemArmor static the protection read
                # serves.
                "Sheltering Prayers",
                "Guardian Archon",
                "Jade Orb of Dragonkind",
                # Phase v0.104.0 parks "if enchanted creature has toxic, that
                # creature gains hexproof" as an unparsed_condition residue.
                "Maze's Mantle",
            ),
            gap=_parked_grant_gap,
            match=_parked_grant_match,
        ),
        Bridge(
            bridge_id="prevention_shield_parse_failure",
            key="board_protection",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): a prevention "
                "shield around you or your creatures parks as an Unimplemented "
                "residue (Light of Sanction's and Hyperion's 'Replacement pattern "
                "matched but line failed replacement parser', Forcefield's 'prevent "
                "all but 1') — retires per card as phase emits a PreventDamage / "
                "prevention replacement"
            ),
            census=(
                "5 hits / 1,944 residues + hollow static defs (emblem placeholders "
                "included) of the legal corpus (the 5 pins), MTGJSON 2026-09-22 @ "
                "phase v0.94.0, 2026-10-08"
            ),
            pins=(
                "Forcefield",
                # Light of Sanction graduated at phase v0.131.0: a typed
                # Prevention replacement.
                "Hyperion, Supreme Hero",
                "Silhouette",
                "Ajani Steadfast",
            ),
            gap=_parked_prevention_gap,
            match=_parked_prevention_match,
        ),
        Bridge(
            bridge_id="attack_you_parse_failure",
            key="pillowfort",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): 'can't attack "
                "you' / 'no more than one creature can attack you' parks as a "
                "residue or a hollow static def (Teferi's Moat, Sivitri, Web of "
                "Inertia, Mirri) — retires per card as phase emits a CantAttack "
                "with the defended player, or MaxAttackersEachCombat"
            ),
            census=(
                "9 hits / 1,944 residues + hollow static defs of the legal corpus "
                "(the 9 pins), MTGJSON 2026-09-22 @ phase v0.94.0, 2026-10-08"
            ),
            pins=(
                "Teferi's Moat",
                "Sivitri, Dragon Master",
                "Chronomantic Escape",
                # Web of Inertia and Champions of Minas Tirith graduated at phase
                # v0.131.0: an AddRestriction ProhibitActivity (Attack) on the
                # opponent's turn. Immortal Obligation graduated at v0.133.0: its
                # duty-counter clause is typed (phase #11303), a CantAttack
                # granted to the returned creature.
                "Mirri, Weatherlight Duelist",
                "Varchild, Betrayer of Kjeldor",
                "Illusionist's Gambit",
            ),
            gap=_parked_attack_you_gap,
            match=_parked_attack_you_match,
        ),
        Bridge(
            bridge_id="granted_unattach_prevention_parse_failure",
            key="board_protection",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): a granted "
                "'Unattach ~: Prevent all combat damage that would be dealt to ~' "
                "parks as Unimplemented inside the GrantAbility — retires on the "
                "phase bump that parses an unattach cost and its PreventDamage"
            ),
            census=(
                "1 hit / 1,944 residues of the legal corpus (Blinding Powder), "
                "MTGJSON 2026-09-22 @ phase v0.94.0, 2026-10-08"
            ),
            pins=("Blinding Powder",),
            gap=_granted_unattach_prevention_gap,
            match=_granted_unattach_prevention_match,
        ),
        Bridge(
            bridge_id="spell_or_ability_redirect_parse_failure",
            key="board_protection",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): 'Choose new "
                "targets for target spell or ability if …' parks as an "
                "Unimplemented residue — retires on the phase bump that emits a "
                "ChangeTargets with its conditions"
            ),
            census=(
                "1 hit / 1,944 residues of the legal corpus (Emissary of Grudges), "
                "MTGJSON 2026-09-22 @ phase v0.94.0, 2026-10-08"
            ),
            pins=("Emissary of Grudges",),
            gap=_parked_redirect_gap,
            match=_parked_redirect_match,
        ),
        Bridge(
            bridge_id="equipped_cant_attack_you_dropped",
            key="pillowfort",
            kind="dropped_clause",
            todo=(
                "upstream phase-rs report candidate (Dan posts): Assault Suit's "
                "'can't attack you or planeswalkers you control' leaves no node "
                "(its static keeps only +2/+2 and haste) — retires on the phase "
                "bump that emits the CantAttack with its defended player"
            ),
            census=(
                "1 hit of the legal corpus's 'Equipped/Enchanted creature … can't "
                "attack you' cards with no attack restriction (Assault Suit; the "
                "Vow cycle, Spectral Grasp and Fealty to the Realm parse), MTGJSON "
                "2026-09-22 @ phase v0.94.0, 2026-10-08"
            ),
            pins=("Assault Suit",),
            gap=_no_attack_restriction_gap,
            match=_equipped_cant_attack_you_match,
        ),
        Bridge(
            bridge_id="enters_and_gains_protection_dropped",
            key="board_protection",
            kind="dropped_clause",
            todo=(
                "upstream phase-rs report candidate (Dan posts): Nick Fury's 'It "
                "enters tapped and attacking and gains indestructible until end of "
                "turn' keeps the put-onto-the-battlefield and drops the grant "
                "(parse_warnings SwallowedClause Duration_UntilEndOfTurn) — "
                "retires on the phase bump that emits the AddKeyword"
            ),
            census=(
                "1 hit of the legal corpus's 'onto the battlefield. It enters … and "
                "gains hexproof/indestructible/shroud' cards with no protective "
                "grant node (Nick Fury, Spymaster), MTGJSON 2026-09-22 @ phase "
                "v0.94.0, 2026-10-08"
            ),
            pins=("Nick Fury, Spymaster",),
            gap=_no_protective_grant_gap,
            match=_enters_and_gains_protection_match,
        ),
        Bridge(
            bridge_id="sokrates_granted_prevention_misparse",
            key="board_protection",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): a granted 'If "
                "this creature would deal combat damage to a player, prevent that "
                "damage' parses as an AddTargetReplacement with event CreateToken "
                "and a Half quantity modification — retires on the phase bump that "
                "emits a granted DamageDone prevention replacement"
            ),
            census=(
                "1 hit / the legal corpus's CreateToken replacements whose "
                "description says 'prevent' (Sokrates, Athenian Teacher), MTGJSON "
                "2026-09-22 @ phase v0.94.0, 2026-10-08"
            ),
            pins=("Sokrates, Athenian Teacher",),
            gap=_misparsed_granted_prevention_gap,
            match=_misparsed_granted_prevention_match,
        ),
        Bridge(
            bridge_id="akiri_unattach_selfref_grant",
            key="board_protection",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): 'unattach an "
                "Equipment from a creature you control' parks as "
                "Unimplemented, so 'that creature … gains indestructible' binds "
                "to SelfRef — retires on the phase bump that parses the unattach "
                "and threads its creature to the grant"
            ),
            census=(
                "1 hit / 1,944 residues of the legal corpus (Akiri, Fearless "
                "Voyager), MTGJSON 2026-09-22 @ phase v0.94.0, 2026-10-08"
            ),
            pins=("Akiri, Fearless Voyager",),
            gap=_unattach_choice_gap,
            match=_unattach_choice_match,
        ),
        Bridge(
            bridge_id="dauntless_bodyguard_chosen_creature",
            key="board_protection",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): 'As this creature "
                "enters, choose another creature you control' parks as "
                "Unimplemented, leaving 'The chosen creature gains "
                "indestructible' an unresolvable ParentTarget — retires on the "
                "phase bump that parses the as-enters choice (CR 614.12)"
            ),
            census=(
                "2 hits / 1,944 residues of the legal corpus say the choice "
                "(Dauntless Bodyguard, Tyrannical Pitlord — no protective grant, "
                "so no match), MTGJSON 2026-09-22 @ phase v0.94.0, 2026-10-08"
            ),
            pins=("Dauntless Bodyguard",),
            gap=_chosen_creature_gap,
            match=_chosen_creature_match,
        ),
        Bridge(
            bridge_id="burning_of_xinye_opponent_destroys_lands",
            key="mass_land_denial",
            scope="each",
            subject="destroy",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): 'target opponent "
                "destroys four lands they control' parks as "
                "Unimplemented(unparsed_verb_arguments) — retires on the phase "
                "bump that emits a player-directed Destroy with a count"
            ),
            census=(
                "1 hit / 696 unparsed_verb_arguments residues corpus-wide (Burning "
                "of Xinye), MTGJSON "
                "2026-09-22 @ phase v0.94.0, 2026-10-08"
            ),
            pins=("Burning of Xinye",),
            gap=_xinye_gap,
            match=_xinye_match,
        ),
        Bridge(
            bridge_id="global_ruin_tracked_set_sacrifice",
            key="mass_land_denial",
            scope="each",
            subject="sacrifice",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): 'chooses from "
                "the lands they control a land of each basic land type, then "
                "sacrifices the rest' parses as Sacrifice{TrackedSet, 1} — retires "
                "on the phase bump that emits a choose-and-sacrifice-the-rest "
                "over lands (ChooseAndSacrificeRest, as Cataclysm has)"
            ),
            census=(
                "1 hit / the legal corpus's 'chooses from the lands they control "
                "… sacrifices the rest' cards (Global Ruin), MTGJSON 2026-09-22 @ "
                "phase v0.94.0, 2026-10-08"
            ),
            pins=("Global Ruin",),
            gap=_tracked_set_sacrifice_gap,
            match=_global_ruin_match,
        ),
        Bridge(
            bridge_id="basic_types_mana_change_dropped",
            key="mass_land_denial",
            scope="each",
            subject="mana_change",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): 'If tapped for "
                "mana, Plains produce {R}, …' parses as a ProduceMana replacement "
                "with no valid_card and no mana_modification — retires on the "
                "phase bump that types the lands and the mana"
            ),
            census=(
                "2 hits / the legal corpus's ProduceMana replacements with no "
                "valid_card (Naked Singularity, Reality Twist; the third, Pulse "
                "of Llanowar, changes your own basics: no match), MTGJSON "
                "2026-11-17 @ phase v0.133.0, 2026-11-30"
            ),
            pins=("Naked Singularity", "Reality Twist"),
            gap=_dropped_mana_change_gap,
            match=_basic_types_produce_match,
        ),
        Bridge(
            bridge_id="opponent_sacrifice_actor_dropped",
            key="edict_makers",
            scope="opponents",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): 'each opponent "
                "[who …] sacrifices a <type>' parses as a Sacrifice naming no "
                "player — retires on the phase bump that carries the actor"
            ),
            census=(
                "1 hit / the legal corpus's 'each opponent … sacrifices' cards "
                "(Variable Solutions; Papalymo Totolymo's clause is an "
                "unbound_subject residue since phase v0.118.0), phase v0.104.0, "
                "2026-10-09"
            ),
            pins=("Variable Solutions",),
            gap=_sacrifice_actor_dropped_gap,
            match=_oracle_match(_OPPONENT_SACRIFICE_RX),
        ),
        Bridge(
            bridge_id="combat_choice_unimplemented_choose",
            key="combat_choice_makers",
            # Scope "opponents" uniformly (the goad_makers precedent): CR 508.1a and
            # 509.1a give attack and block declarations to the active and defending
            # players; these cards hand the choice to you, exercised over opponents'
            # combat decisions.
            scope="opponents",
            quote_oracle=True,
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): the effect "
                "grammar has no choose-attackers/choose-blockers verb — 'you "
                "choose which creatures attack/block' and 'choose how those "
                "creatures block' park as Unimplemented(name='choose'/"
                "'creatures'/'15—20') — retires on a phase bump that "
                "structures the combat-choice effect (CR 508.1a / 509.1a: "
                "the declaration choices the card transfers to you)"
            ),
            census=(
                "5 hits / 35,397 phase records, all commander-legal (Master "
                "Warcraft, Melee, Odric Master Tactician, Brutal Hordechief, "
                "Berserker's Frenzy 15—20 arm; War's Toll's residue-shaped "
                "'attack if able' deliberately excluded by the choose "
                "anchor; Berserker's 1—14 ForceBlock arm fails the "
                "which/how idiom), phase v0.23.0, 2026-07-16"
            ),
            pins=(
                "Master Warcraft",
                "Brutal Hordechief",
                "Odric, Master Tactician",
                "Melee",
                "Berserker's Frenzy",
            ),
            gap=_combat_choice_gap,
            match=_combat_choice_match,
        ),
        Bridge(
            bridge_id="keep_n_wrath_unimplemented_choose",
            key="keep_n_wrath",
            scope="each",
            quote_oracle=True,
            kind="dropped_clause",
            todo=(
                "upstream phase-rs grammar candidate (Dan posts): the "
                "'choose …, then sacrifice/destroy the rest' choose step "
                "parses as Unimplemented(name='choose'/'for') instead of the "
                "TargetOnly node the Single Combat class gets — retires on a "
                "phase bump that promotes the choose to TargetOnly, at which "
                "point _keep_n_wrath's Shape-B chain reads it structurally "
                "(the gap stands this row down per-card the moment the "
                "chain lands). Promise of Loyalty's vow-counter variant "
                "graduated at phase v0.94.0 (a first-class "
                "ChooseAndSacrificeRest node, read by keep_n_casr_reads)."
            ),
            census=(
                "4 fire / whole pool (Duneblast 'Choose creature', Stick "
                "Together 'choose a party from among creatures they "
                "control', Mount Doom 'Choose creatures', Promise of "
                "Loyalty — no residue at all), 3 vetoed (Last One Standing "
                "'Choose a creature at random' — a random keep protects "
                "nothing; Balance + Limited Resources — lands-choose rest "
                "clauses, mass land denial per the KEEP_N_CHOOSE_TYPES "
                "gate, verified-review F1), phase v0.23.0, 2026-07-16; "
                "4 fire at phase v0.94.0 (Duneblast, Stick Together, Mount "
                "Doom, Balancing Act — 'chooses a number of permanents … "
                "then sacrifices the rest' is a Sacrifice with no choose "
                "node); Promise of Loyalty and Single Combat read "
                "structurally via keep_n_casr_reads, Limited Resources is a "
                "Land-gated ChooseAndSacrificeRest, 2026-09-26"
            ),
            # Duneblast and Mount Doom retired (2026-11-27): phase types their
            # choose as ``ChooseObjectsIntoTrackedSet`` at every tag from
            # v0.66.0, read by ``_keep_n_tracked_rest``
            # (``phase-upstream-issues/vetting-2026-11-27.md``).
            pins=("Stick Together",),
            gap=_knw_gap,
            match=_knw_match,
        ),
        Bridge(
            bridge_id="withercrown_unless_lose_life",
            key="lifeloss_makers",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): the "
                "trigger parser's 'unless' clause handling fails a "
                "GRANTED 'you lose N life unless you sacrifice ~' body, "
                "parking it as an Unimplemented('Unsupported unless "
                "clause') residue — retires on a phase bump that "
                "structures the unless-clause payoff (a PayLife-shaped "
                "unless-cost, CR 119.4)"
            ),
            census=(
                "1 hit / 31,622 commander-legal (65 'Unsupported unless "
                "clause' residues scanned, 8 life-related across 4 "
                "distinct cards — the other 3 are third-person opponent-"
                "directed punishers this bridge's self-scoped anchor "
                "deliberately excludes; see the module comment above), "
                "phase v0.20.0, 2026-07-11"
            ),
            pins=("Withercrown",),
            gap=_withercrown_gap,
            match=_withercrown_match,
        ),
        Bridge(
            bridge_id="night_shift_optional_paylife_dieroll",
            key="lifeloss_makers",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): the "
                "clause grammar's die-roll ability parser fails the "
                "optional 'you may pay 1 life. If you do, ...' rider, "
                "parking the whole ability effect as "
                "Unimplemented(name='unknown') — retires on a grammar "
                "verb / phase bump that structures the optional PayLife "
                "rider"
            ),
            census=(
                "1 hit / 31,622 commander-legal (Night Shift of the "
                "Living Dead; Yavimaya Bloomsage // Channel's structurally "
                "similar mana-ability rider deliberately excluded by the "
                "die-roll anchor — see the module comment above), phase "
                "v0.20.0, 2026-07-11"
            ),
            pins=("Night Shift of the Living Dead",),
            gap=_night_shift_gap,
            match=_night_shift_match,
        ),
        Bridge(
            bridge_id="zuko_modal_unconditional_paylife",
            key="lifeloss_makers",
            kind="dropped_clause",
            todo=(
                "upstream phase-rs report candidate (Dan posts): a modal "
                "ability's shared 'and you lose N life' cost/effect "
                "outside the mode list (CR 700.2) is dropped WHOLESALE — "
                "the trigger's execute.effect is a bare GenericEffect "
                "placeholder, none of the mode_abilities carry it either "
                "— retires on a phase bump that structures the shared "
                "modal rider"
            ),
            census=(
                "1 hit / 31,622 commander-legal (Zuko, Conflicted), "
                "phase v0.20.0, 2026-07-11"
            ),
            pins=("Zuko, Conflicted",),
            gap=_zuko_gap,
            match=_zuko_match,
        ),
        Bridge(
            bridge_id="keyword_dropped_paylife",
            key="lifeloss_makers",
            # Filed dropped_clause at v0.20.0, when the keyword left no node at all;
            # by v0.94.0 phase parks the whole keyword line ("Warp—{B}, Pay 2
            # life.") as an Unimplemented(name='unknown') residue — phase tried and
            # failed, so the kind follows the evidence (test_bridge_ledger's
            # kind↔evidence check). The id keeps its history.
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): the "
                "Warp / Blitz / Morph keyword grammar fails a life-cost "
                "variant (v0.20.0: no keyword entry at all; v0.94.0: the "
                "line parked as an Unimplemented residue — unlike "
                "Flashback's Composite/PayLife structure) — retires on a "
                "phase bump that parses these keywords' own cost payload "
                "(test_dropped_keyword_costs_canary fails RETIRE-READY then; "
                "retire crosswalk.core._dropped_keyword_costs with this row)"
            ),
            census=(
                "3 hits / 31,622 commander-legal (Timeline Culler [Warp], "
                "Tenacious Underdog [Blitz], Zombie Cutthroat [Morph]), "
                "phase v0.20.0, 2026-07-11; Tenacious Underdog's blitz parses "
                "at v0.104.0 (2026-10-08), Zombie Cutthroat's morph (a typed "
                "Morph PayLife cost) at v0.131.0"
            ),
            pins=("Timeline Culler",),
            gap=_keyword_dropped_gap,
            match=_keyword_dropped_match,
        ),
        Bridge(
            bridge_id="sacrifice_cost_subject_dropped",
            key="sacrifice_outlets",
            # phase types the Sacrifice and drops its subject: a wrong typed
            # node, no residue.
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): 'you may "
                "sacrifice one or more creatures' as an additional cost parses "
                "as a Sacrifice whose filter names no type — retires on the "
                "phase bump that types the subject (the outlet link then reads "
                "it)"
            ),
            census=(
                "1 hit / 32,573 commander-legal (Plumb the Forbidden); the "
                "empty-filter Sacrifice shape holds 3 (Choice of Damnations' "
                "and Tectonic Split's are another player's or lands), phase "
                "v0.133.0, 2026-11-29"
            ),
            pins=("Plumb the Forbidden",),
            gap=_untyped_sacrifice_gap,
            match=_oracle_match(_SACRIFICE_CREATURES_COST_RX),
        ),
        Bridge(
            bridge_id="sacrifice_cost_aftermath_face_missing",
            key="sacrifice_outlets",
            kind="missing_face",
            todo=(
                "upstream phase-rs report candidate (Dan posts): phase has no "
                "record of Start // Finish's Finish half, so its additional "
                "cost reaches no tree but the text-only one — retires when "
                "phase emits the face (the outlet link then reads it)"
            ),
            census=(
                "1 hit / 1,583 text-only faces of 32,573 commander-legal "
                "(Start // Finish), phase v0.133.0, 2026-11-29"
            ),
            pins=("Start // Finish",),
            gap=_missing_face_gap,
            match=_oracle_match(_SACRIFICE_A_CREATURE_COST_RX),
        ),
        Bridge(
            bridge_id="cheat_dropped_clause_zero_residue",
            key="cheat_into_play",
            kind="dropped_clause",
            todo=(
                "upstream phase-rs report candidate (Dan posts): a family "
                "of type/count/destination degradations on reveal-then-put "
                "chains — an emptied SearchLibrary/Dig/RevealUntil filter "
                "(Curse of Misfortunes' self-referential 'Curse card' "
                "subtype, Empty the Laboratory's 'equal to the number "
                "sacrificed' dynamic count), a swallowed condition with "
                "ZERO residue (Matter Reshaper's 'mana value 3 or less', "
                "Eladamri's 'if you reveal a creature card'), or the "
                "reveal/put mechanism itself never becoming a node "
                "(Turntimber Symbiosis, Game Preserve, Wakanda Forever!'s "
                "modal-to-Hand collapse, Green Sun's Twilight's X-gated "
                "destination) — retires PER-NODE as each filter/count/"
                "destination lands real evidence (the existing structural "
                "arms fire on their own, no edit needed here)"
            ),
            census=(
                "8 hits / 31,622 commander-legal, matched against each "
                "card's own verbatim dropped-clause phrasing (a card-name-"
                "keyed enumeration, not a generic substring — CONTEXT.md's "
                "third residue class), phase v0.20.0, 2026-07-11"
            ),
            pins=(
                "Matter Reshaper",
                "Eladamri, Korvecdal",
                # Curse of Misfortunes graduated at phase v0.131.0: its
                # SearchLibrary filter is a typed Enchantment — Curse.
                "Empty the Laboratory",
                "Wakanda Forever!",
                "Game Preserve",
                "Green Sun's Twilight",
            ),
            gap=_cheat_no_battlefield_type_evidence,
            match=_cheat_dropped_clause_match,
        ),
        Bridge(
            bridge_id="cheat_kept_destination_hand_misparse",
            key="cheat_into_play",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): a "
                "RevealUntil whose revealer and putter are DIFFERENT "
                "actors ('its controller reveals... puts that card onto "
                "the battlefield') mis-parses kept_destination as 'Hand' "
                "instead of 'Battlefield' — retires on a phase bump that "
                "reads the actual destination clause instead of "
                "defaulting when the actors diverge"
            ),
            census=(
                "2 hits / 31,622 commander-legal, matched against each "
                "card's own verbatim reveal-until-then-put sentence, "
                "phase v0.20.0, 2026-07-11 (Telemin Performance shares "
                "the divergent-actor shape but structures its put as a "
                "SEPARATE, correctly-typed ChangeZone node — closed "
                "structurally this session via "
                "_cheat_reveal_until_you_enters_put in "
                "crosswalk_signals.py, not this bridge)"
            ),
            pins=("Chaos Mutation", "Chaotic Transformation"),
            gap=_cheat_no_battlefield_type_evidence,
            match=_cheat_kept_dest_misparse_match,
        ),
        Bridge(
            bridge_id="cheat_modal_mode_unsupported_qualifier",
            key="cheat_into_play",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): the "
                "modal parser can't structure a 'total mana value N or "
                "less' qualifier on a mode's 'put any number of nonland "
                "permanent cards... onto the battlefield' effect, parking "
                "the WHOLE mode as Unimplemented(name="
                "'modal_mode_unsupported_qualifier') — retires on a phase "
                "bump that structures the qualifier"
            ),
            census=(
                "1 hit / 31,622 commander-legal Unimplemented nodes named "
                "'modal_mode_unsupported_qualifier' mentioning 'onto the "
                "battlefield', phase v0.20.0, 2026-07-11 (Ao, the Dawn "
                "Sky is the SOLE hit — the diagnostic name itself is rare "
                "corpus-wide)"
            ),
            pins=("Ao, the Dawn Sky",),
            gap=_cheat_modal_unsupported_gap,
            match=_cheat_modal_unsupported_match,
        ),
        Bridge(
            bridge_id="vexing_arcanix_reveal_misread_damage_drop",
            key="direct_damage",
            kind="dropped_clause",
            todo=(
                "upstream phase-rs report candidate (Dan posts): Vexing "
                "Arcanix's 'Otherwise, they put it into their graveyard "
                "and ~ deals 2 damage to them' trailing damage clause is "
                "dropped after an Unimplemented('otherwise') residue (a "
                "SEPARATE upstream bug also misreads the earlier RevealTop's "
                "player as Controller() instead of the activated ability's "
                "own targeted player — out of THIS bridge's scope). Retires "
                "on a phase bump that structures the 'otherwise' branch's "
                "own damage clause"
            ),
            census=(
                "1 hit / 31,622 commander-legal (Vexing Arcanix, a "
                "singleton idiom), phase v0.20.0, 2026-07-11"
            ),
            pins=("Vexing Arcanix",),
            gap=_no_player_reaching_damage_node,
            match=_vexing_arcanix_match,
        ),
        Bridge(
            bridge_id="curse_shaken_faith_enchant_player_them",
            key="direct_damage",
            kind="dropped_clause",
            todo=(
                "upstream phase-rs report candidate (Dan posts): the Aura "
                "target-restriction line (CR 303.4c — 'Enchant player' vs. "
                "'Enchant creature/permanent') is not preserved on the "
                "AttachedTo marker node — a bare zero-field tag with no "
                "type field — so a sibling bare ParentTarget damage "
                "recipient can't structurally resolve back to a player. "
                "Retires on a phase bump that adds an enchant-type field to "
                "AttachedTo (or splits it into typed variants, matching "
                "Curse of the Pierced Heart's already-structural "
                "Or[TriggeringPlayer, Typed(Planeswalker)] shape)"
            ),
            census=(
                "1 hit / 31,622 commander-legal ('enchant player' cards "
                "scanned: 42 total; only Curse of Shaken Faith both matches "
                "the damage-clause idiom AND still lacks a typed reach — "
                "Curse of the Pierced Heart's structurally-identical-"
                "looking clause is ALREADY typed, the other 40 'enchant "
                "player' Curses have non-damage payoffs), phase v0.20.0, "
                "2026-07-11"
            ),
            pins=("Curse of Shaken Faith",),
            gap=_no_player_reaching_damage_node,
            match=_curse_shaken_faith_match,
        ),
        Bridge(
            bridge_id="flames_blood_hand_headline_clause_drop",
            key="direct_damage",
            kind="dropped_clause",
            todo=(
                "upstream phase-rs report candidate (Dan posts): Flames of "
                "the Blood Hand's HEADLINE sentence ('~ deals 4 damage to "
                "target player or planeswalker.') is dropped wholesale — "
                "only the third sentence's 'gains no life instead' "
                "replacement survives as a unit. Retires on a phase bump "
                "that structures the first sentence alongside the "
                "replacement it currently emits alone"
            ),
            census=(
                "1 hit / 31,622 commander-legal (Flames of the Blood Hand, "
                "a singleton idiom), phase v0.20.0, 2026-07-11"
            ),
            pins=("Flames of the Blood Hand",),
            gap=_no_player_reaching_damage_node,
            match=_flames_blood_hand_match,
        ),
        Bridge(
            bridge_id="insult_injury_aftermath_face_unparsed",
            key="direct_damage",
            kind="missing_face",
            todo=(
                "upstream phase-rs / W2c report candidate (Dan posts): "
                "Insult // Injury's Aftermath back face ('Injury deals 2 "
                "damage to target creature and 2 damage to target player or "
                "planeswalker') gets ZERO units in its ConceptTree — "
                "neither phase's own parse nor the W2c text-only fallback "
                "structures this face at all. Retires when either path "
                "produces at least one unit for this face's text"
            ),
            census=(
                "1 hit / 31,622 commander-legal (Insult // Injury, a "
                "singleton idiom — the only zero-unit Aftermath back face "
                "carrying a direct-damage clause), phase v0.20.0, "
                "2026-07-11"
            ),
            pins=("Insult // Injury",),
            gap=_no_player_reaching_damage_node,
            match=_insult_injury_match,
        ),
        Bridge(
            bridge_id="captain_rex_nebula_crash_land_final_step_drop",
            key="direct_damage",
            kind="dropped_clause",
            todo=(
                "upstream phase-rs report candidate (Dan posts): the "
                "granted 'Crash Land' trigger decomposes into a REAL typed "
                "chain (Unimplemented('crash') -> RollDie -> Sacrifice) but "
                "the chain's own sub_ability terminates at Sacrifice "
                "(sub_ability=None) — the FINAL 'it deals that much damage "
                "to any target' step carries no node. Retires on a phase "
                "bump that extends this chain one more link"
            ),
            census=(
                "1 hit / 31,622 commander-legal (Captain Rex Nebula, a "
                "singleton idiom), phase v0.20.0, 2026-07-11"
            ),
            pins=("Captain Rex Nebula",),
            gap=_no_player_reaching_damage_node,
            match=_captain_rex_nebula_match,
        ),
        Bridge(
            bridge_id="ellie_vengeful_hunter_damage_half_dropped",
            key="direct_damage",
            kind="dropped_clause",
            todo=(
                "upstream phase-rs report candidate (Dan posts): 'Pay 2 "
                "life, Sacrifice another creature: ~ deals 2 damage to "
                "target player and gains indestructible until end of turn.' "
                "collapses into a single GenericEffect carrying ONLY the "
                "keyword-grant half (AddKeyword(Indestructible)) as a typed "
                "static-ability modification; the damage half is dropped "
                "entirely, not even as an Unimplemented residue. Retires on "
                "a phase bump that structures both halves of this compound "
                "activated-ability effect"
            ),
            census=(
                "1 hit / 31,622 commander-legal (Ellie, Vengeful Hunter, a "
                "singleton idiom), phase v0.20.0, 2026-07-11"
            ),
            pins=("Ellie, Vengeful Hunter",),
            gap=_no_player_reaching_damage_node,
            match=_ellie_vengeful_hunter_match,
        ),
        Bridge(
            bridge_id="kaboom_trailing_clause_drop",
            key="direct_damage",
            kind="dropped_clause",
            todo=(
                "upstream phase-rs report candidate (Dan posts): the top-"
                "level TargetOnly(target=Player()) DOES structurally choose "
                "'target players or planeswalkers,' but the trailing "
                "'~ deals damage equal to that card's mana value to that "
                "player or planeswalker' clause after the RevealUntil sub-"
                "ability chain (sub_ability=None) is dropped entirely — no "
                "node ties the computed mana-value amount back to the "
                "established target. Retires on a phase bump that extends "
                "the chain past RevealUntil"
            ),
            census=(
                "1 hit / 31,622 commander-legal (Kaboom!, a singleton "
                "idiom), phase v0.20.0, 2026-07-11"
            ),
            pins=("Kaboom!",),
            gap=_no_player_reaching_damage_node,
            match=_kaboom_match,
        ),
        Bridge(
            bridge_id="kicker_ptplayer_modal_new_target",
            key="direct_damage",
            kind="dropped_clause",
            todo=(
                "upstream phase-rs report candidate (Dan posts): a kicker-"
                "mode's own NEW 'target player or planeswalker' choice (CR "
                "702.33d — not a back-reference) is tagged ParentTarget, the "
                "same bare marker used for a genuine back-reference "
                "(Aggressive Sabotage) — with no typed Or[Player, "
                "Planeswalker] discriminator preserved; phase's "
                "SequentialSibling kicker-mode grammar collapses both "
                "shapes into the identical tag. Retires on a phase bump "
                "that gives the kicked-mode's own target its own typed "
                "shape (matching Curse of the Pierced Heart's already-"
                "structural Or[TriggeringPlayer, Typed(Planeswalker)])"
            ),
            census=(
                "2 hits / 31,622 commander-legal ('kicked, it (also) deals "
                "N damage to target player or planeswalker' idiom scanned "
                "corpus-wide: Goblin Barrage, Unstable Footing — both a "
                "FRESH kicker-mode target, CR 702.33d, not the Aggressive "
                "Sabotage back-reference shape this module's ParentTarget "
                "resolution already serves correctly), phase v0.20.0, "
                "2026-07-11"
            ),
            pins=("Goblin Barrage", "Unstable Footing"),
            gap=_no_player_reaching_damage_node,
            match=_kicker_ptplayer_match,
        ),
        Bridge(
            bridge_id="base_pt_tk_sticker_parse_failure",
            key="base_pt_set",
            scope="any",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): the cost "
                "grammar has no token for Unfinity's Stickers '{TK}' "
                "placeholder cost, so the WHOLE ability (cost AND effect) "
                "parks as an opaque Unimplemented residue — retires on a "
                "phase bump that parses (or explicitly stubs) the {TK} "
                "cost token"
            ),
            census=(
                "1 hit / 31,622 commander-legal Unimplemented residues "
                "whose description contains both a '{TK}' cost token and "
                "the animate hook, phase v0.20.0, 2026-07-11 (exactly the "
                "1 pin — the only {TK}-costed ability corpus-wide whose "
                "text also names a base-P/T animate hook)"
            ),
            pins=("Cool Fluffy Loxodon",),
            gap=_base_pt_tk_animate_match,
            match=_base_pt_tk_animate_match,
        ),
        Bridge(
            bridge_id="base_pt_becomecopy_no_pt_override",
            key="base_pt_set",
            scope="any",
            # The override drops with ZERO trace (no field, no residue): a dropped
            # clause, not a parse failure (CONTEXT.md; the kind↔evidence check).
            kind="dropped_clause",
            todo=(
                "upstream phase-rs report candidate (Dan posts): a "
                "BecomeCopy 'except it's N/N' fixed P/T override drops "
                "with ZERO trace (no additional_modifications field at "
                "all, confirmed via direct tree dump) — retires on a phase "
                "bump that structures the 'except it's N/N' override "
                "clause into BecomeCopy.additional_modifications"
            ),
            census=(
                "2 hits / 31,622 commander-legal BecomeCopy nodes with no "
                "additional_modifications whose oracle text matches "
                "'becomes a copy of ... except it's N/N', phase v0.20.0, "
                "2026-07-11; 1 after excluding the standard clone-SHELL "
                "idiom ('... except it's 0/0 and has this ability' — "
                "Mimeoplasm, Revered One — corpus-verified NOT a legacy "
                "base_pt_set member via the deleted legacy IR engine "
                "directly) — exactly the 1 remaining pin"
            ),
            pins=("Mindlink Mech",),
            gap=_base_pt_becomecopy_no_mods_gap,
            match=_base_pt_becomecopy_no_mods_match,
        ),
        Bridge(
            bridge_id="donate_superlative_player_unbound_subject",
            key="donate_makers",
            kind="upstream_parse_failure",
            todo=(
                "FILED upstream as phase-rs/phase#8170 (2026-08-29): the v0.46.0 "
                "fail-closed subject binder (#7003) parks 'the player "
                "who/with <superlative> gains control of ~' as an "
                "Unimplemented('unbound_subject') residue — a typed "
                "GiveControl{SelfRef -> Any} through v0.45.0. Retires on a "
                "phase bump that binds a superlative-comparison player "
                "subject (the same class as Timesifter's 'takes an extra "
                "turn' and Celestial Convergence's 'wins the game', not "
                "bridged — one card each)"
            ),
            census=(
                "6 hits / 35,798 corpus records, all commander-legal "
                "(Ghazbán Ogre, Loxodon Peacekeeper, Sokenzan Renegade, "
                "Thoughtbound Primoc, Wild Dogs, Wild Mammoth), phase "
                "v0.66.0, 2026-08-29"
            ),
            pins=("Thoughtbound Primoc",),
            gap=_no_control_change_node,
            match=_donate_superlative_match,
        ),
        Bridge(
            bridge_id="land_creatures_condition_reference_dropped",
            key="land_creatures_matter",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): the "
                "condition parser fails a compound Or between a 'you "
                "control a land creature' state-check and a landfall "
                "self-state check, parking the WHOLE condition as "
                "Unrecognized — retires on a phase bump that structures "
                "the 'land creature' state-check half"
            ),
            census=(
                "1 hit / 31,622 commander-legal Unrecognized condition "
                "nodes whose text mentions 'land creature', phase v0.20.0, "
                "2026-07-12"
            ),
            pins=("Earth Rumble Wrestlers",),
            gap=_land_creatures_condition_ref_gap,
            match=_land_creatures_condition_ref_match,
        ),
        Bridge(
            bridge_id="ramp_dropped_add_mana_clause",
            key="ramp",
            kind="grammar_straggler",
            todo=(
                "post-deletion grammar sprint (task #82): NARROWED — 22 of "
                "the former 24 names graduated into tree_synthesis._arm_"
                "ramp_dropped_add_mana_clause (a per-Unimplemented-node "
                "'add {mana-expression}' read, never a whole-card regex). "
                "NARROWED AGAIN (task #87): Braid of Fire graduated a "
                "SECOND time when build_concept_tree grew a dedicated "
                "'keyword' AbilityUnit origin for a keyword's own effect "
                "payload (crosswalk._keyword_effect_units) — its Mana "
                "effect is now a real effect_concepts('ramp') hit, no "
                "bridge needed. The 1 left is genuinely un-synthesizable "
                "by any current arm: Raggadragga, Goreguts Boss needs a "
                "'creature WITH a mana ability' filter-predicate grammar "
                "verb (a matters-lane idiom, not an add-mana clause — it "
                "never emits one, and its keywords list is empty so the "
                "new origin doesn't touch it either). Retires when its "
                "own gap closes."
            ),
            census=(
                "1 hit / 31,622 commander-legal (narrowed from 2, "
                "ADR-0039 task #87), phase v0.23.0, 2026-07-13"
            ),
            pins=("Raggadragga, Goreguts Boss",),
            gap=_ramp_dropped_clause_gap,
            match=_ramp_dropped_clause_match,
        ),
        Bridge(
            bridge_id="exile_grant_all_activated_abilities",
            key="exile_matters",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): the "
                "static parser recognizes but fails to structure "
                "'~ has all activated abilities of all cards [you own] in "
                "exile with <kind> counters on them' — no GrantAbility/"
                "GrantStaticAbility node results — retires on a phase "
                "bump that parses this ability-suite-import idiom into a "
                "typed grant node"
            ),
            census=(
                "2 hits / 31,622 commander-legal static_structure "
                "Unimplemented residues matching the 'has all activated "
                "abilities ... in exile with ... counters' idiom, phase "
                "v0.20.0, 2026-07-12 (exactly the 2 pins — Mairsil, the "
                "Pretender and Rex, Cyber-Hound; Warden of the Beyond's "
                "superficially similar 'owns a card in exile' condition "
                "is a DIFFERENT idiom, already closed by the existing "
                "gap-marker text-fallback arm)"
            ),
            pins=("Mairsil, the Pretender", "Rex, Cyber-Hound"),
            gap=_mairsil_rex_gap,
            match=_mairsil_rex_match,
        ),
        Bridge(
            bridge_id="candlekeep_inspiration_exile_gy_pt_setter",
            key="exile_matters",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): the "
                "effect parser drops the WHOLE dynamic base-P/T-setter "
                "clause 'creatures you control have base power and "
                "toughness X/X, where X is the number of cards you own in "
                "exile and in your graveyard that are instant cards, are "
                "sorcery cards, and/or have an Adventure' as "
                "Unimplemented(name='creatures') — no SetDynamicPower/"
                "SetDynamicToughness pair anywhere — retires on a phase "
                "bump that structures this dual-zone dual-type-filter X "
                "count"
            ),
            census=(
                "1 hit / 31,622 commander-legal Unimplemented(name="
                "'creatures') residues matching 'where x is the number of "
                "cards you own in exile', phase v0.20.0, 2026-07-12 "
                "(exactly the 1 pin)"
            ),
            pins=("Candlekeep Inspiration",),
            gap=_candlekeep_gap,
            match=_candlekeep_match,
        ),
        Bridge(
            bridge_id="close_encounter_warped_exile_additional_cost",
            key="exile_matters",
            kind="dropped_clause",
            todo=(
                "upstream phase-rs report candidate (Dan posts): the "
                "additional-cost clause 'choose a creature you control or "
                "a warped creature card you own in exile' is dropped with "
                "ZERO trace — unit.costs is empty and no Unimplemented "
                "residue carries the clause text either — retires on a "
                "phase bump that structures this additional-cost choice "
                "into unit.costs"
            ),
            census=(
                "1 hit / 31,622 commander-legal cards whose oracle text "
                "matches 'warped creature card you own in exile', phase "
                "v0.20.0, 2026-07-12 (exactly the 1 pin)"
            ),
            pins=("Close Encounter",),
            gap=_close_encounter_gap,
            match=_close_encounter_match,
        ),
        Bridge(
            bridge_id="kaya_emblem_cast_from_exile_drop",
            key="exile_matters",
            kind="dropped_clause",
            todo=(
                "upstream phase-rs report candidate (Dan posts): a "
                "granted trigger's own description names casting 'from "
                "your hand, from your graveyard, or from among cards you "
                "own in exile' but the granted CastFromZone's target "
                "filter carries ONLY the hand-zone branch — the "
                "graveyard/exile alternate-source clause is dropped from "
                "the target filter — retires on a phase bump that "
                "structures the full Or-zone target"
            ),
            census=(
                "1 hit / 31,622 commander-legal CreateEmblem triggers "
                "whose own description names 'in exile' paired with a "
                "CastFromZone target that doesn't reach the exile zone, "
                "phase v0.20.0, 2026-07-12 (exactly the 1 pin)"
            ),
            pins=("Kaya the Inexorable",),
            gap=_kaya_emblem_cast_from_exile_drop,
            match=_kaya_emblem_cast_from_exile_drop,
        ),
        Bridge(
            bridge_id="voltron_attach_count_scaling_dropped",
            key="voltron_matters",
            # Phase v0.104.0 parks Animal Friend's clause as a
            # ``put_counter_tail`` residue, and v0.118.0 parks Sage's Reverie's
            # too (it dropped it before): the gap reads no count node, so the
            # row serves both, and the pin's residue makes it a parse failure.
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): an Aura/"
                "Equipment attachment-count scaling clause ('for each "
                "Aura/Equipment ... attached', 'where X is the number of "
                "Equipment you control') is dropped — the corresponding "
                "count/value node decomposes as a bare Fixed constant "
                "with no ObjectCount/Aggregate scoped to Equipment/Aura "
                "anywhere in the tree — retires on a phase bump that "
                "structures this scaling clause into a dynamic count "
                "operand"
            ),
            census=(
                "3 hits / 33 commander-legal cards matching the tight "
                "'for each Aura/Equipment ... attached' / 'where X is the "
                "number of Equipment you control' anchor AND unserved by "
                "every other voltron_matters arm (incl. the shared "
                "_apply_membership_floor creature-gated word tell), phase "
                "v0.20.0, 2026-07-12. At the v0.35.2 bump Judgment Bolt's "
                "'where X is the number of Equipment you control' scaling "
                "structured upstream (its pin graduated — served by the "
                "lane's dynamic-count read); Animal Friend and Sage's "
                "Reverie's 'for each ... attached' scaling still drops. "
                "NOTE: the legacy VOLTRON_PAYOFF_REGEX's bare 'equipment "
                "you control' branch is deliberately NOT reused here — it "
                "over-fires on Affinity-for-Equipment reminder text and "
                "imperative attach-ACTION clauses (Armed and Armored, "
                "Goldwardens' Gambit, Oxidda Finisher, Rebel Salvo, and 5 "
                "more of the existing attach-housekeeping shed class), "
                "all correctly excluded by this tighter anchor"
            ),
            pins=("Sage's Reverie",),
            gap=_voltron_scaling_gap,
            match=_voltron_scaling_match,
        ),
        Bridge(
            bridge_id="warchanter_skald_condition_dropped",
            key="voltron_matters",
            kind="dropped_clause",
            todo=(
                "upstream phase-rs report candidate (Dan posts): a "
                "Taps-mode trigger's 'if it's enchanted or equipped' "
                "condition clause is dropped — the trigger's own "
                "condition field decomposes as None, with the clause "
                "text surviving only in the trigger's whole-ability "
                "description — retires on a phase bump that structures "
                "this condition into a typed RequiresCondition/filter"
            ),
            census=(
                "1 hit / 31,622 commander-legal Taps-mode triggers with "
                "condition=None whose own description names 'enchanted "
                "or equipped', phase v0.20.0, 2026-07-12 (exactly the 1 "
                "pin)"
            ),
            pins=("Warchanter Skald",),
            gap=_warchanter_condition_gap,
            match=_warchanter_condition_match,
        ),
        Bridge(
            bridge_id="opp_discard_fungal_shambler_dropped_conjunct",
            key="opponent_discard",
            scope="opponents",
            kind="dropped_clause",
            todo=(
                "upstream phase-rs report candidate (Dan posts): the "
                "SECOND conjunct of a 'you draw a card and that opponent "
                "discards a card' compound trigger effect drops WHOLESALE "
                "with zero residue (not even an Unimplemented node) — "
                "retires on a phase bump that structures the second "
                "conjunct"
            ),
            census=(
                "1 hit / 31,622 commander-legal (the shared no-typed-"
                "Discard-node gap is broad; this bridge's own narrow "
                "match is the scalpel), phase v0.20.0, 2026-07-12"
            ),
            pins=("Fungal Shambler",),
            gap=_no_typed_discard_node,
            match=_fungal_shambler_match,
        ),
        Bridge(
            bridge_id="opp_discard_driven_despair_missing_face",
            key="opponent_discard",
            scope="opponents",
            kind="missing_face",
            todo=(
                "retires when phase (or a W2c text-only-tree successor) "
                "gains a real structural parse for an Aftermath back-"
                "half's GRANTED-ability quoted text — the existing W2c "
                "text-only tree already supplies the raw oracle for this "
                "bridge to read, but a genuine typed read of the "
                "granted trigger itself is the eventual retirement path"
            ),
            census=(
                "1 hit / 31,622 commander-legal zero-unit text-only "
                "trees matching this back-reference-shaped anchor, phase "
                "v0.20.0, 2026-07-12 (Consign // Oblivion's own zero-unit "
                "Oblivion face is already served by the pre-existing "
                "_TEXT_ONLY_OPP_DISCARD_RX sweep, disjoint from this "
                "anchor)"
            ),
            pins=("Driven // Despair",),
            gap=_driven_despair_gap,
            match=_driven_despair_match,
        ),
        Bridge(
            bridge_id="plus_one_rock_hydra_static_parse_failure",
            key="plus_one_matters",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): the "
                "static/replacement parser fails the whole "
                "'if it has a +1/+1 counter on it, remove a +1/+1 "
                "counter ... and prevent that damage' line — retires on "
                "a phase bump that structures this damage-prevention "
                "replacement's self-condition into a typed "
                "HasCounters/QuantityCheck node the existing condition-"
                "site arms already read"
            ),
            census=(
                "1 hit / 31,622 commander-legal static_structure "
                "residues matching 'if it has a +1/+1 counter on it', "
                "phase v0.20.0, 2026-07-12 (exactly the 1 pin)"
            ),
            pins=("Rock Hydra",),
            gap=_rock_hydra_gap,
            match=_rock_hydra_match,
        ),
        Bridge(
            bridge_id="named_synergy_parked_reference",
            key="named_synergy",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): a named "
                "reference inside a clause phase fails closed on (a replacement "
                "parser failure, a perpetual grant) or drops (a coin-flip "
                "rider, a 'dealt damage this game by' filter) — each card "
                "retires as phase types its clause with a Named filter the "
                "_named_synergy lane reads"
            ),
            census=(
                "4 legal cards (Sheltered Valley, Ominous Traveler, Goblin "
                "Artisans, Gollum, Obsessed Stalker) of the 28 the "
                "NAMED_PERMANENT_REGEX idiom matches; the rest read "
                "structurally or name the card's own token or new name, phase "
                "v0.104.0, 2026-10-09"
            ),
            pins=("Sheltered Valley", "Ominous Traveler"),
            gap=_named_synergy_gap,
            match=_named_synergy_match,
        ),
        Bridge(
            bridge_id="lightning_runner_untap_all_dropped",
            key="creatures_matter",
            kind="dropped_clause",
            todo=(
                "upstream phase-rs report candidate (Dan posts): the "
                "pay-{E} sub-ability chain structures GainEnergy/"
                "PayEnergy/AdditionalPhase but drops the sandwiched "
                "'untap all creatures you control' clause with ZERO "
                "trace (no SetTapState node anywhere) — retires on a "
                "phase bump that structures the untap clause"
            ),
            census=(
                "1 hit / 105,561 commander-legal (Lightning Runner, "
                "anchored to its full surrounding sentence, not the bare "
                "'untap all creatures you control' substring — that "
                "alone hits 32 commander-legal cards, every other one "
                "already structurally read via "
                "_mass_untap_creature_filter's own SetTapState walk, so "
                "the shared no-SetTapState gap stands every one of them "
                "down on its own), phase v0.20.0, 2026-07-12"
            ),
            pins=("Lightning Runner",),
            gap=_lightning_runner_gap,
            match=_lightning_runner_match,
        ),
        Bridge(
            bridge_id="moku_haste_grant_misscoped_selfref",
            key="creatures_matter",
            # A misparse — the grant survives on a mis-scoped def ("not dropped
            # outright"), so phase tried and failed; never a dropped clause.
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): a "
                "static def folds 'Moku gets +2/+1 AND creatures you "
                "control gain haste' into ONE affected=SelfRef def whose "
                "OWN modifications list also carries the team "
                "AddKeyword('Haste') — the grant is mis-scoped to the "
                "wrong affected population, not dropped outright (the "
                "def's own description still names it) — retires on a "
                "phase bump that splits the conjunctive grant into its "
                "own team-scoped def"
            ),
            census=(
                "1 hit / 105,561 commander-legal (Moku, Meandering "
                "Drummer), phase v0.20.0, 2026-07-12"
            ),
            pins=("Moku, Meandering Drummer",),
            gap=_moku_haste_grant_gap,
            match=_moku_haste_grant_match,
        ),
        Bridge(
            bridge_id="illusionists_gambit_additional_combat_swallowed",
            key="extra_combats",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): the "
                "Condition_If clause grammar's SwallowedClause warning "
                "on Illusionist's Gambit's 'after this phase, there is "
                "an additional combat phase' sentence leaves the card's "
                "one static def (affected=SelfRef) with an EMPTY "
                "modifications list — no AdditionalPhase node anywhere "
                "on the tree — retires on a phase bump that structures "
                "the additional-combat-phase clause"
            ),
            census=(
                "1 hit / 31,622 commander-legal (Illusionist's Gambit; "
                "still SwallowedClause at v0.23.0, unchanged from "
                "v0.20.0), phase v0.23.0, 2026-07-12"
            ),
            pins=("Illusionist's Gambit",),
            gap=_illusionists_gambit_gap,
            match=_illusionists_gambit_match,
        ),
        Bridge(
            bridge_id="folded_object_text_only_each_player_loses",
            key="lifeloss_makers",
            scope="each",
            kind="missing_face",
            todo=(
                "retires on a phase bump that emits card-data records for "
                "non-traditional folded objects (a Dungeon's rooms as "
                "typed LoseLife triggers — the gap's zero-units check "
                "goes False the moment ANY record lands) or on the "
                "ADR-0025 grammar sprint giving folded objects typed "
                "trees; until then the W2c text-only tree is the ONLY "
                "carrier of the room text"
            ),
            census=(
                "1 hit / 38,261 distinct oracle_ids, swept over every "
                "text-only-tree-eligible object whose oracle carries the "
                "bounded 'each player loses N life' idiom: Tomb of "
                "Annihilation alone (a Dungeon — not itself commander-"
                "legal; it serves via the ADR-0025 fold on its venturing "
                "commander, e.g. Acererak the Archlich), MTGJSON "
                "2026-07-25 @ phase v0.35.2"
            ),
            pins=("Tomb of Annihilation",),
            gap=_text_only_tree_gap,
            match=_each_player_loses_match,
        ),
        Bridge(
            bridge_id="damage_prevention_replacement_parse_failure",
            key="damage_prevention",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs regression (v0.86.0 → v0.94.0, report "
                "candidate — Dan posts): the replacement parser fails static "
                "'prevent all / that / all but N of that damage' lines it "
                "structured through v0.86.0 as DamageDone replacements with "
                "shield_kind Prevention — retires on the phase bump that "
                "restores them (the synth_damage_prevention arm reads the "
                "replacement again and the residue goes away)"
            ),
            census=(
                "5 hits / 7 Unimplemented residues of the two names whose "
                "text says 'prevent', corpus-wide (Light of Sanction, "
                "Well-Laid Plans, Ironscale Hydra, Hyperion, Supreme Hero, "
                "Silhouette — exactly the v0.86.0 members lost; Phyrexian "
                "Vindicator + Stuffy Doll Avatar vetoed as prevent-and-"
                "reflect), MTGJSON 2026-09-22 @ phase v0.94.0, 2026-09-26"
            ),
            pins=(
                # Light of Sanction and Ironscale Hydra graduated at phase
                # v0.131.0 (typed Prevention replacements); Well-Laid Plans's line
                # parks as a prevention_source_scope residue the damage_prevention
                # lane reads.
                "Hyperion, Supreme Hero",
                "Silhouette",
            ),
            gap=_prevention_parse_failure_gap,
            match=_prevention_parse_failure_match,
        ),
        Bridge(
            bridge_id="gated_prevention_parked",
            key="damage_prevention",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs regression (report candidate — Dan posts): "
                "an 'As long as …, prevent all damage that would be dealt to "
                "…' line fails closed as an as_long_as_gate residue (v0.118.0; "
                "Camel's was a Prevention replacement through v0.86.0, then a "
                "hollow static def) — retires on the phase bump that "
                "structures the gated prevention"
            ),
            census=(
                "2 hits / 6 as_long_as_gate residues corpus-wide (Camel, "
                "Spirit of Resistance; Togglodyte's 'prevent all damage it "
                "would deal' is a drawback, left out), phase v0.118.0, "
                "2026-10-30"
            ),
            pins=("Camel",),
            gap=_prevention_gated_gap,
            match=_prevention_gated_match,
        ),
        Bridge(
            bridge_id="fumble_plural_attachment_anaphor",
            key="voltron_makers",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs regression (v0.86.0 → v0.94.0, report "
                "candidate — Dan posts): 'then attach them to another "
                "creature' became Unimplemented(plural_attachment_anaphor) "
                "where v0.86.0 emitted an Attach (attachment ParentTarget) — "
                "retires on the phase bump that resolves the plural anaphor "
                "to a typed Attach/AttachAll the lane's gear-attach arms read"
            ),
            census=(
                "1 hit / 2 plural_attachment_anaphor residues corpus-wide "
                "(Fumble; Helm of Kaldra has no GainControlAll and is served "
                "by the lane), MTGJSON 2026-09-22 @ phase v0.94.0, 2026-09-26; "
                "the gain-control half is an attached_to_qualifier residue at "
                "v0.104.0, 2026-10-08"
            ),
            pins=("Fumble",),
            gap=_plural_attach_anaphor_gap,
            match=_plural_attach_anaphor_match,
        ),
        # ── Phase v0.104.0 fail-closed residues, by residue class ─────────────
        # unparsed_condition
        _residue_row(
            "tetsuo_equipped_condition_parked",
            "voltron_matters",
            "unparsed_condition",
            "the 'if it's equipped' gate on a modal attack trigger",
            ("Tetsuo, Imperial Champion",),
            _tetsuo_gap,
            _oracle_match(_TETSUO_RX),
            hits=1,
        ),
        _residue_row(
            "tetsuo_equipped_condition_damage_parked",
            "direct_damage",
            "unparsed_condition",
            "the 'if it's equipped' gate on a modal attack trigger",
            ("Tetsuo, Imperial Champion",),
            _tetsuo_gap,
            _oracle_match(_TETSUO_RX),
            hits=1,
        ),
        _residue_row(
            "ochre_jelly_counter_condition_parked",
            "plus_one_matters",
            "unparsed_condition",
            "the Split copy's +1/+1-counter condition",
            ("Ochre Jelly",),
            _split_copy_gap,
            _oracle_match(_SPLIT_COPY_RX),
            hits=1,
        ),
        _residue_row(
            "dies_payload_condition_parked",
            "self_death_payoff",
            "unparsed_condition",
            "a dies trigger's intervening-if payload",
            ("Fyndhorn Druid",),
            _dies_payload_gap,
            _oracle_match(_DIES_PAYLOAD_RX),
            hits=2,
        ),
        _residue_row(
            "darigaaz_egg_counter_removal_parked",
            "named_counter_misc",
            "unparsed_condition",
            "the egg-counter upkeep",
            ("Darigaaz Reincarnated",),
            _egg_counter_gap,
            _oracle_match(_EGG_COUNTER_RX),
            hits=1,
        ),
        _residue_row(
            "conditional_combat_pump_parked",
            "combat_trigger_boost",
            "unparsed_condition",
            "an intervening-if on a combat-keyed pump trigger",
            # Septic Rats graduated at phase v0.131.0: an IsPoisoned
            # (DefendingPlayer) condition on its Pump.
            ("Sickle Dancer",),
            _combat_pump_gap,
            _oracle_match(_COMBAT_PUMP_RX),
            hits=3,
        ),
        _residue_row(
            "plains_upkeep_lifegain_parked",
            "lifegain_makers",
            "unparsed_condition",
            "the 'if that player controls a Plains' gate",
            ("Spiritual Sanctuary",),
            _plains_lifegain_gap,
            _oracle_match(_PLAINS_LIFEGAIN_RX),
            hits=1,
        ),
        _residue_row(
            "pump_condition_parked",
            "effect_boost",
            "unparsed_condition",
            "an intervening-if 'gets +N/+N until end of turn' on another creature",
            # Septic Rats graduated at phase v0.131.0 (see
            # conditional_combat_pump_parked).
            ("Alex Wilder, Runaway",),
            _pump_condition_gap,
            _oracle_match(_PUMP_CONDITION_RX),
            hits=1,
        ),
        _residue_row(
            "self_pump_condition_parked",
            signal_keys.SELF_BOOST,
            "unparsed_condition",
            "an intervening-if '~ gets +N/+N until end of turn' on the card itself",
            ("Sickle Dancer",),
            _self_pump_condition_gap,
            _oracle_match(_SELF_PUMP_CONDITION_RX),
            hits=1,
        ),
        _residue_row(
            "copy_spell_condition_parked",
            "spell_copy_makers",
            "unparsed_condition",
            "an intervening-if CopySpell",
            (
                "Ashnod the Uncaring",
                "Ink-Treader Nephilim",
                "Spellweaver Helix",
                "Uldaros Theorix",
            ),
            _copy_spell_condition_gap,
            _oracle_match(_COPY_SPELL_CONDITION_RX),
            hits=4,
        ),
        _residue_row(
            "conditional_threaten_haste_parked",
            "keyword_grant_target",
            "unparsed_condition",
            "an intervening-if on a gain-control-until-end-of-turn trigger",
            ("Might Makes Right",),
            _threaten_haste_gap,
            _oracle_match(_THREATEN_HASTE_RX),
            hits=1,
        ),
        _residue_row(
            "conditional_alt_win_parked",
            "win_lose_game",
            "unparsed_condition",
            "a conditional 'you win / they lose the game'",
            ("Ramses, Assassin Lord",),
            _alt_win_gap,
            _oracle_match(_ALT_WIN_RX),
            hits=2,
            scope="any",
        ),
        # target_has_unknown_keyword_condition
        _residue_row(
            "bring_low_counter_condition_parked",
            "plus_one_matters",
            "target_has_unknown_keyword_condition",
            "the 'if that creature has a +1/+1 counter on it' damage upgrade",
            ("Bring Low",),
            _bring_low_gap,
            _oracle_match(_BRING_LOW_RX),
            hits=1,
        ),
        _residue_row(
            "hadanas_climb_counter_threshold_parked",
            "plus_one_matters",
            "target_has_unknown_keyword_condition",
            "the +1/+1-counter threshold transform",
            ("Hadana's Climb // Winged Temple of Orazca",),
            _counter_threshold_gap,
            _oracle_match(_COUNTER_THRESHOLD_RX),
            hits=1,
        ),
        # put_counter_tail
        _residue_row(
            "sigurd_lore_counter_saga_parked",
            "saga_matters",
            "put_counter_tail",
            "'put a lore counter on target Saga you control or remove one from it'",
            ("Sigurd, Jarl of Ravensthorpe",),
            _lore_saga_gap,
            _oracle_match(_LORE_SAGA_RX),
            hits=1,
        ),
        # unparsed_verb_arguments
        Bridge(
            bridge_id="second_verb_reveal_hand_parked",
            key="hand_disruption",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs regression (v0.104.0 → v0.118.0, report "
                "candidate — Dan posts): 'target player loses 1 life and reveals "
                "their hand' parks whole as unparsed_verb_arguments, subject "
                "peeled; retires when phase types the LoseLife + RevealHand again"
            ),
            census=(
                "1 hit / 780 unparsed_verb_arguments residues corpus-wide "
                "(Thoughtcutter Agent), phase v0.118.0, 2026-10-30"
            ),
            pins=("Thoughtcutter Agent",),
            gap=_second_verb_reveal_hand_gap,
            match=_oracle_match(_SECOND_VERB_REVEAL_HAND_RX),
            scope="opponents",
        ),
        _residue_row(
            "face_up_creature_pump_parked",
            "effect_boost",
            "unparsed_verb_arguments",
            "'if it's a creature, it gets +N/+N until end of turn'",
            ("Trail of Mystery",),
            _face_up_pump_gap,
            _oracle_match(_FACE_UP_PUMP_RX),
            hits=1,
        ),
        # perpetual_modify_pt
        _residue_row(
            "perpetual_x_pump_parked",
            "scaling_pump",
            "perpetual_modify_pt",
            "a perpetual +X/+X counted pump",
            ("Gyox, Brutal Carnivora", "Mycoid Resurrection"),
            _perpetual_x_pump_gap,
            _oracle_match(_PERPETUAL_X_PUMP_RX),
            hits=2,
        ),
        # granter_reference_unreached
        _residue_row(
            "johan_combat_self_grant_parked",
            "wants_cloning",
            "granter_reference_unreached",
            "the begin-combat self-grant",
            ("Johan",),
            _johan_gap,
            _oracle_match(_JOHAN_RX),
            hits=1,
        ),
        # unrecognized_clause_head
        _residue_row(
            "dunedain_rangers_ring_tempt_parked",
            "ring_tempters",
            "unrecognized_clause_head",
            "the conditional Ring temptation",
            ("Dúnedain Rangers",),
            _ring_tempt_gap,
            _oracle_match(_RING_TEMPT_RX),
            hits=1,
        ),
        # additional_phase / emblem_creation
        *(
            Bridge(
                bridge_id=f"hollow_graveyard_cast_permission_{suffix}",
                key=key,
                kind="upstream_parse_failure",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): a conditional "
                    "alternative-cost graveyard cast permission parses as a hollow "
                    "Continuous static since v0.104.0 — retires on a phase bump that "
                    "types it as a GraveyardCastPermission again"
                ),
                census=(
                    "1 hit / the hollow statics saying 'you may cast this card from "
                    "your graveyard' without a typed GraveyardCastPermission "
                    "(Glimpse the Cosmos), phase v0.104.0, 2026-10-09"
                ),
                pins=("Glimpse the Cosmos",),
                gap=_hollow_graveyard_cast_gap,
                match=_oracle_match(_HOLLOW_GRAVEYARD_CAST_RX),
            )
            for suffix, key in (
                ("recast", "permanent_recast"),
                ("self_recurring", "self_recurring"),
            )
        ),
        Bridge(
            bridge_id="exile_from_hand_trigger_unknown_mode",
            key="exile_matters",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): the compound "
                "'cards are put into exile from your hand or a spell or ability "
                "you control exiles one or more permanents' trigger event is an "
                "Unknown mode since v0.104.0 — retires on a phase bump that types "
                "the event (a ChangesZone Hand→Exile watcher, as through v0.94.0)"
            ),
            census=(
                "2 hits / the corpus's Unknown trigger modes (Hero of Bretagard, "
                "Ranar the Ever-Watchful), phase v0.104.0, 2026-10-09"
            ),
            pins=("Hero of Bretagard", "Ranar the Ever-Watchful"),
            gap=_exile_from_hand_gap,
            match=_oracle_match(_EXILE_FROM_HAND_RX),
        ),
        Bridge(
            bridge_id="explore_payoff_trigger_unknown_mode",
            key="explore_matters",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): 'Whenever a "
                "creature you control explores a land card / a nonland card' is "
                "an Unknown trigger mode at v0.104.0 — retires on the phase bump "
                "that types it as an Explored watcher (the land / nonland split "
                "as its filter)"
            ),
            census=(
                "1 hit / 307 Unknown trigger modes of the corpus (Nicanzil, "
                "Current Conductor, both of its triggers), phase v0.104.0"
            ),
            pins=("Nicanzil, Current Conductor",),
            gap=_explore_event_gap,
            match=_oracle_match(_EXPLORES_RX),
        ),
        Bridge(
            bridge_id="foretell_payoff_trigger_unknown_mode",
            key="foretell_matters",
            kind="upstream_parse_failure",
            todo=(
                "upstream phase-rs report candidate (Dan posts): 'Whenever you "
                "foretell a card' is an Unknown trigger mode at v0.104.0 — "
                "retires on the phase bump that types the foretell event"
            ),
            census=(
                "1 hit / 307 Unknown trigger modes of the corpus (Dream "
                "Devourer), phase v0.104.0"
            ),
            pins=("Dream Devourer",),
            gap=_foretell_event_gap,
            match=_oracle_match(_FORETELL_EVENT_RX),
        ),
        Bridge(
            bridge_id="reflexive_food_trigger_dropped",
            key="food_makers",
            kind="dropped_clause",
            todo=(
                "upstream phase-rs report candidate (Dan posts): The Fourth "
                "Doctor's 'When you do, create a Food token' is an Unknown "
                "trigger mode ('when you do') with no execute at all — retires "
                "on the phase bump that parses the reflexive trigger (CR 603.12) "
                "and its Token"
            ),
            census=(
                "1 hit / 2 'when you do' Unknown trigger modes of the corpus (The "
                "Fourth Doctor; Dialogue Tree's makes no Food), phase v0.104.0"
            ),
            pins=("The Fourth Doctor",),
            gap=_reflexive_food_gap,
            match=_oracle_match(_REFLEXIVE_FOOD_RX),
        ),
        Bridge(
            bridge_id="modal_venture_dropped",
            key="venture_makers",
            kind="dropped_clause",
            todo=(
                "upstream phase-rs report candidate (Dan posts): You Find a Cursed "
                "Idol's 'Steal Its Eyes — Create a Treasure token and venture into "
                "the dungeon' keeps the Token and drops the venture — retires on "
                "the phase bump that emits the VentureIntoDungeon"
            ),
            census=(
                "1 hit / the 2 legal cards saying 'venture into the dungeon' with "
                "no VentureIntoDungeon node (You Find a Cursed Idol; Keen-Eared "
                "Sentry is a hoser the match leaves out), phase v0.104.0"
            ),
            pins=("You Find a Cursed Idol",),
            gap=_modal_venture_gap,
            match=_oracle_match(_TREASURE_AND_VENTURE_RX),
        ),
        _residue_row(
            "artifact_or_human_graveyard_cast_parked",
            "type_matters",
            "unknown",
            "an artifact-or-Human graveyard cast permission",
            ("Arcade Gannon",),
            _artifact_or_human_cast_gap,
            _oracle_match(_ARTIFACT_OR_HUMAN_CAST_RX),
            hits=1,
            subject="Human",
        ),
        _residue_row(
            "additional_combat_phase_parked",
            "extra_combats",
            ("additional_phase", "emblem_creation"),
            '"after this phase, there is an additional combat phase"',
            ("Lightning Runner", "Zariel, Archduke of Avernus"),
            _additional_combat_gap,
            _oracle_match(_ADDITIONAL_COMBAT_RX),
            hits=2,
        ),
    )
}


# ── Phase v0.104.0 drops: clauses no residue carries ───────────────────────────
# Clauses phase v0.104.0 drops whole, or parses with the datum the lane needs gone,
# so the tree carries nothing to read: the burn, sweep, shrink, modified, shield
# and forage clauses below. (The residue-carried redirects, counter bonuses and
# -X/-X shrinks recover instead — ``clause_grammar.REPLACEMENT_TOKENS`` and its
# ``debuff`` static row.)
def _no_damage_all_node(tree: ConceptTree) -> bool:
    """No ``DamageAll`` sweep anywhere on the card (the ``mass_removal`` lane's
    damage arm)."""
    return not tree.has_typed("DamageAll")


def _no_shrink_node(tree: ConceptTree) -> bool:
    """No P/T shrink the ``debuff_makers`` lane reads: no ``Pump`` / ``PumpAll``
    lowering a stat (a dynamic amount phase can't sign counts, so a typed -X/-X
    stands the row down) and no -1/-1 counter placed on a creature not
    restricted to yours (CR 613.4c, 122.1). A perpetual shrink is read through
    its pump view on the unit (``crosswalk.perpetual``: Davriel's Withering),
    which the typed walk below never sees."""
    if any(c.perpetual and pump_is_negative(c.node) for c in tree.iter_concepts()):
        return False
    for n in tree.iter_typed():
        tag = tag_of(n)
        if tag in ("Pump", "PumpAll") and (
            pump_is_negative(n)
            or any(
                tag_of(getattr(n, f, None)) not in ("Fixed", None)
                for f in ("power", "toughness")
            )
        ):
            return False
        if (
            tag in ("PutCounter", "PutCounterAll")
            and counter_kind(n).upper() == "M1M1"
            and filter_controller(getattr(n, "target", None)) != "You"
        ):
            return False
    # a static shrink (Elesh Norn's "creatures your opponents control get -2/-2")
    return not any(
        -1 in pt_mod_signs(sdef)
        for unit in tree.iter_units()
        for sdef in unit.static_defs()
    )


def _no_modified_reference(tree: ConceptTree) -> bool:
    """No unit carries phase's ``Modified`` predicate
    (:func:`references_modified`, CR 700.9)."""
    return not any(references_modified(unit) for unit in tree.iter_units())


def _no_shield_counter_node(tree: ConceptTree) -> bool:
    """No node on the card names a shield counter (CR 122.1c)."""
    return not any(counter_kind(n).lower() == "shield" for n in tree.iter_typed())


# A sweep by damage parsed as keyword grants: Path of Mettle's "it deals 1 damage
# to each creature that doesn't have first strike, double strike, vigilance, or
# haste". (The row's other shape, "~ deals N damage to target player and each
# creature that player controls" with the creature half dropped, is parked whole
# since phase v0.131.0 and read by the recovery stage's swept-board mark.)
_ONE_SIDED_SWEEP_RX = re.compile(
    r"\bdeals \d+ damage to each creature that doesn't have\b", re.IGNORECASE
)
# A shrink phase drops with no node: Decimator Beetle's attack trigger keeps only
# its "remove a -1/-1 counter" half; Zealous Persecution keeps only its anthem
# half. A row emits one key, so Zealous Persecution's one-sided sweep reaches
# ``debuff_makers`` here and never ``mass_removal``.
# A wither grant phase fails to parse: Everlasting Torment's "All damage is
# dealt as though its source had wither" survives only as a parser residue.
_DROPPED_WITHER_RX = re.compile(
    r"\bas though (?:its|their) sources? had wither\b", re.IGNORECASE
)


def _no_wither_node(tree: ConceptTree) -> bool:
    """No wither on the card's tree: no printed keyword and no ``AddKeyword``
    granting it (CR 702.80a)."""
    if any(normalised_keyword_name(k) == "wither" for k in tree.card_keywords):
        return False
    return not any(
        tag_of(n) == "AddKeyword" and normalised_keyword(n) == "wither"
        for n in tree.iter_typed()
    )


_DROPPED_SHRINK_RX = re.compile(
    r"\bput a -1/-1 counter on up to one target creature defending player "
    r"controls\b|\bcreatures your opponents control get -\d+/-\d+\b",
    re.IGNORECASE,
)
# A modified reference phase drops: a replacement's "if you control a modified
# creature" (Heir of the Ancient Fang), a count's "for each modified creature you
# controlled" (Lethal Exploit), "Enchant modified creature" (Lion Umbra), and an
# attack trigger's intervening-if "if it's modified" (Ian the Reckless: parked
# whole as an ``unparsed_condition`` residue until phase v0.131.0, which drops the
# condition and parks only the damage clause). Lethal Throwdown's "If the modified
# creature was sacrificed" is typed by ``misparsed_shapes``' sacrificed-guard row
# (2026-12-02), and its additional cost by phase, so it left the row.
_DROPPED_MODIFIED_RX = re.compile(
    r"\b(?:you control a modified creature|for each modified creature you "
    r"control(?:led)?|enchant modified creature"
    r"|if it's modified)\b",
    re.IGNORECASE,
)


# A shield counter phase drops: Elspeth Resplendent's -3 "onto the battlefield with
# a shield counter on it" (a ``Dig`` with no counters), Undercover Operative's
# "except it enters with a shield counter on it" (the ``BecomeCopy`` replacement
# keeps the copy only).
_DROPPED_SHIELD_RX = re.compile(r"\bwith a shield counter on it\b", re.IGNORECASE)


# Osteomancer Adept: "{T}: Until end of turn, you may cast creature spells from
# your graveyard by foraging in addition to paying their other costs." Phase
# v0.104.0 types the cast permission (``CastFromZone``) and drops its forage cost
# entirely — no residue, no ``Forage`` node, no Food sacrifice. CR 701.61a: "To
# forage means 'Exile three cards from your graveyard or sacrifice a Food'", so
# the card is a Food payoff (``food_matters``, beside ``forages``' reads).
_BY_FORAGING_RX = re.compile(r"\bby foraging\b", re.IGNORECASE)


def _no_forage_cost_gap(tree: ConceptTree) -> bool:
    """No forage on the card: no ``Forage`` action and no filter naming a Food
    (phase writes most forage costs as a Food sacrifice)."""
    return not any(
        tag_of(n) == "Forage" or "Food" in filter_subtypes(n) for n in tree.iter_typed()
    )


# ── spell_redirect: a redirect of a spell's target parked as a residue ──────
# "change that spell's target to another creature" (Meddle, Quicksilver Dragon),
# "Choose new targets for target spell or ability" (Emissary of Grudges): CR
# 115.7, the same redirect ``lanes.core_makers._spell_redirect`` reads off a
# ``ChangeTargets`` node, parked whole.
_SPELL_REDIRECT_RX = re.compile(
    r"change (?:that|the) spell'?s target|choose new targets for target spell",
    re.IGNORECASE,
)


def _redirect_parked(tree: ConceptTree) -> bool:
    return _says(_SPELL_REDIRECT_RX, tree.residues())


# ── xspell_matters: an {X}-spell payoff whose {X} qualifier phase loses ─────
# The payoff ``lanes.triggers_damage._xspell_matters`` reads is a cast watcher
# or a card filter carrying ``HasXInManaCost`` (CR 107.3). Paradox Surveyor's
# dig and Scalar Scholar's perpetual grant drop the {X} card filter with no
# trace. (Unbound Flourishing's parked "contains {X}" clause parses since phase
# v0.118.0; its row retired.)
_X_CARD_RX = re.compile(
    r"\bcards? (?:you own )?with \{X\} in (?:its|their) mana costs?", re.IGNORECASE
)


def _no_x_cost_filter(tree: ConceptTree) -> bool:
    """No node names a card with {X} in its mana cost."""
    return all(tag_of(n) != "HasXInManaCost" for n in tree.iter_typed())


# ── team_boost_or_grant: a team keyword grant phase loses ─────────────────────────────
# "creatures you control gain <evergreen keyword>" (CR 702), the grant
# ``lanes.triggers_damage`` reads off an AddKeyword over your creatures: folded
# into the card's own SelfRef pump (Moku's "gets +2/+1 and creatures you control
# gain haste", Wargling's trample — the Moku misparse the creatures_matter row
# bridges) or on an aftermath half phase has no record for (Appeal // Authority's
# "Creatures you control gain vigilance"); one dropped beside a PumpAll (Tromp
# the Domains) the lane reads off the recovery stage's decoration
# (``crosswalk.pump_keyword_grants``). The lane's own team test
# (``crosswalk.is_team_boost_or_grant_filter``) admits only the whole team, so nothing
# may
# stand between the clause's start (a sentence, a comma, an "and") and
# "creatures": "Other red attacking creatures
# you control gain trample" (Tori D'Avenant) is a subset grant the lane would
# reject once phase typed it. The keywords are the lane's, in oracle spelling.
_TEAM_GAIN_KEYWORDS = "|".join(
    sorted(kw.replace("strike", " strike") for kw in TEAM_BOOST_OR_GRANT_GRANT_KW)
)
_TEAM_GAIN_KEYWORD_RX = re.compile(
    r"(?:^|[.,;:\u2014]\s*|\band\s+)creatures you control gain "
    rf"(?:{_TEAM_GAIN_KEYWORDS})\b",
    re.IGNORECASE | re.MULTILINE,
)


def _team_grant_on_self(tree: ConceptTree) -> bool:
    """A SelfRef static def whose own text grants your team a keyword (the
    misparse :func:`_moku_haste_grant_gap` reads, any keyword)."""
    return _selfref_def_says(tree, _TEAM_GAIN_KEYWORD_RX)


def _text_only_face(tree: ConceptTree) -> bool:
    return tree.is_text_only


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="forage_cast_permission_cost_dropped",
                key="food_matters",
                kind="dropped_clause",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): Osteomancer "
                    "Adept's 'cast creature spells from your graveyard by foraging "
                    "in addition to paying their other costs' keeps the "
                    "CastFromZone and drops the forage cost (no node, no residue) "
                    "— retires on the phase bump that types the cost"
                ),
                census=(
                    "1 hit / the legal corpus's 'by foraging' cards (Osteomancer "
                    "Adept; the other seven forage cards parse), MTGJSON "
                    "2026-09-22 @ phase v0.104.0"
                ),
                pins=("Osteomancer Adept",),
                gap=_no_forage_cost_gap,
                match=_oracle_match(_BY_FORAGING_RX),
            ),
            Bridge(
                bridge_id="one_sided_sweep_creature_half_dropped",
                key="mass_removal",
                kind="dropped_clause",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): Path of "
                    "Mettle's 'deals 1 damage to each creature that doesn't have "
                    "first strike, …' parses as keyword grants. Retires on the "
                    "bump that types the DamageAll"
                ),
                census=(
                    "1 hit / the legal corpus (Path of Mettle) @ phase v0.131.0, "
                    "2026-11-24; Chandra's Flame Wave, Chandra, Flame's Fury and "
                    "Mob Verdict park whole since v0.131.0 and are read by "
                    "recovery's EACH_PERMANENT mark"
                ),
                pins=("Path of Mettle // Metzali, Tower of Triumph",),
                gap=_no_damage_all_node,
                match=_oracle_match(_ONE_SIDED_SWEEP_RX),
            ),
            Bridge(
                bridge_id="shrink_clause_dropped",
                key="debuff_makers",
                scope="any",
                kind="dropped_clause",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): a -1/-1 "
                    "shrink dropped with no node — Decimator Beetle's 'put a -1/-1 "
                    "counter on up to one target creature defending player "
                    "controls', Zealous Persecution's 'creatures your opponents "
                    "control get -1/-1'. Retires on the bump that types the "
                    "PutCounter / PumpAll"
                ),
                census=(
                    "2 hits / 32,046 commander-legal (Decimator Beetle, Zealous "
                    "Persecution), MTGJSON 2026-10-17 @ phase v0.104.0"
                ),
                pins=("Decimator Beetle", "Zealous Persecution"),
                gap=_no_shrink_node,
                match=_oracle_match(_DROPPED_SHRINK_RX),
            ),
            Bridge(
                bridge_id="wither_grant_unparsed",
                key="minus_counters_matter",
                scope="each",
                kind="upstream_parse_failure",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): a wither "
                    "grant phase fails to parse (an effect-parser residue) — "
                    "Everlasting Torment's 'All "
                    "damage is dealt as though its source had wither' (damage "
                    "to a creature is -1/-1 counters, CR 702.80a): Auntie Ool's "
                    "-1/-1 counter need never saw it, and Blight Curse cut it "
                    "as dead weight (2026-11-02). Retires on the bump that "
                    "types the grant"
                ),
                census=(
                    "1 hit / 32,046 commander-legal (Everlasting Torment), "
                    "MTGJSON 2026-10-17 @ phase v0.118.0"
                ),
                pins=("Everlasting Torment",),
                gap=_no_wither_node,
                match=_oracle_match(_DROPPED_WITHER_RX),
            ),
            Bridge(
                bridge_id="modified_reference_dropped",
                key="modified_matters",
                kind="dropped_clause",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): a 'modified' "
                    "reference dropped with no node — a count (Lethal Exploit), an "
                    "enchant restriction "
                    "(Lion Umbra), an attack trigger's intervening-if (Ian the "
                    "Reckless, since v0.131.0); Heir of the Ancient Fang's "
                    "replacement condition is typed since v0.118.0. Retires on the "
                    "bump that carries the Modified predicate"
                ),
                census=(
                    "4 hits / 32,046 commander-legal (Lethal Exploit, Lethal "
                    "Throwdown, Lion Umbra; Ian the Reckless at v0.131.0), MTGJSON "
                    "2026-10-17 @ phase v0.104.0; Lethal Throwdown served "
                    "structurally since 2026-12-02 (misparsed_shapes' sacrificed "
                    "guard) and dropped from the read"
                ),
                pins=(
                    "Lethal Exploit",
                    "Lion Umbra",
                    "Ian the Reckless",
                ),
                gap=_no_modified_reference,
                match=_oracle_match(_DROPPED_MODIFIED_RX),
            ),
            Bridge(
                bridge_id="shield_counter_dropped",
                key="shield_counter_makers",
                kind="dropped_clause",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): 'with a shield "
                    "counter on it' dropped — Elspeth Resplendent's -3 Dig carries "
                    "no counters, Undercover Operative's BecomeCopy replacement "
                    "keeps the copy only. Retires on the bump that types the "
                    "counter"
                ),
                census=(
                    "2 hits / 32,046 commander-legal (Elspeth Resplendent, "
                    "Undercover Operative), MTGJSON 2026-10-17 @ phase v0.104.0"
                ),
                pins=("Elspeth Resplendent", "Undercover Operative"),
                gap=_no_shield_counter_node,
                match=_oracle_match(_DROPPED_SHIELD_RX),
            ),
            Bridge(
                bridge_id="spell_redirect_parse_failure",
                key="spell_redirect",
                kind="upstream_parse_failure",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): a redirect of "
                    "a spell's target parks as an Unimplemented residue — Meddle's "
                    "and Quicksilver Dragon's 'change that spell's target to "
                    "another creature' (unrecognized_clause_head), Emissary of "
                    "Grudges' 'Choose new targets for target spell or ability' "
                    "(effect_structure). Retires per card as phase types the "
                    "ChangeTargets"
                ),
                census=(
                    "3 hits / the legal corpus's redirect residues (Emissary of "
                    "Grudges, Meddle, Quicksilver Dragon), MTGJSON 2026-10-17 @ "
                    "phase v0.104.0, 2026-10-24"
                ),
                pins=("Emissary of Grudges", "Meddle", "Quicksilver Dragon"),
                gap=_redirect_parked,
                match=_oracle_match(_SPELL_REDIRECT_RX),
            ),
            Bridge(
                bridge_id="xspell_card_filter_dropped",
                key="xspell_matters",
                kind="dropped_clause",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): 'a card with "
                    "{X} in its mana cost' dropped from a card filter with no node "
                    "— Paradox Surveyor's dig keeps only 'a land card', Scalar "
                    "Scholar's perpetual grant reads every card you own. Retires "
                    "on the bump that carries HasXInManaCost there"
                ),
                census=(
                    "2 hits / 32,046 commander-legal (Paradox Surveyor, Scalar "
                    "Scholar), MTGJSON 2026-10-17 @ phase v0.104.0"
                ),
                pins=("Paradox Surveyor", "Scalar Scholar"),
                gap=_no_x_cost_filter,
                match=_oracle_match(_X_CARD_RX),
            ),
            Bridge(
                bridge_id="team_keyword_grant_misscoped_selfref",
                key="team_boost_or_grant",
                kind="upstream_parse_failure",
                todo=(
                    "the moku_haste_grant_misscoped_selfref report (Dan posts), "
                    "any keyword: 'gets +N/+N and creatures you control gain "
                    "<keyword>' folds into one SelfRef def (Moku, Meandering "
                    "Drummer's haste, Wargling's trample). Retires on the bump "
                    "that splits the team grant into its own def"
                ),
                census=(
                    "2 hits / 32,046 commander-legal (Moku, Meandering Drummer, "
                    "Wargling; Optimus Prime, Inspiring Leader too, legal "
                    "nowhere), MTGJSON 2026-10-17 @ phase v0.104.0"
                ),
                pins=("Moku, Meandering Drummer", "Wargling"),
                gap=_team_grant_on_self,
                match=_oracle_match(_TEAM_GAIN_KEYWORD_RX),
            ),
            Bridge(
                bridge_id="team_keyword_grant_aftermath_face",
                key="team_boost_or_grant",
                kind="missing_face",
                todo=(
                    "the W2c gap (ADR-0038): phase has no record for an aftermath "
                    "half (Appeal // Authority's Authority, 'Creatures you "
                    "control gain vigilance until end of turn'). Retires when the "
                    "face gets a unit"
                ),
                census=(
                    "2 hits / 32,046 commander-legal (Appeal // Authority, "
                    "Driven // Despair), MTGJSON 2026-10-17 @ phase v0.104.0"
                ),
                pins=("Appeal // Authority",),
                gap=_text_only_face,
                match=_oracle_match(_TEAM_GAIN_KEYWORD_RX),
            ),
        )
    }
)


# ── land_protection: the land recursion phase loses ─────────────────────────
# (Tomik, Distinguished Advokist's parked lands shield is read by the clause
# grammar since phase v0.133.0's own-target block: ``crosswalk.targeting_shields``
# in ``lanes.stax_and_tempo._land_protection_shield``.)


# Sacred Ground's "Whenever a spell or ability an opponent controls causes a
# land to be put into your graveyard from the battlefield, return that card to
# the battlefield": phase types the return but reads the event as an ``Unknown``
# mode, the phrase only in the mode's own text, so no read knows the returned
# card is a land of yours.
_LAND_TO_GRAVEYARD_RX = re.compile(
    r"\bcauses? a land to be put into your graveyard from the battlefield\b",
    re.IGNORECASE,
)


def _land_to_graveyard_event_gap(tree: ConceptTree) -> bool:
    return _says(_LAND_TO_GRAVEYARD_RX, tree.unknown_trigger_modes())


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="land_return_trigger_unknown_mode",
                key="permanent_recast",
                kind="upstream_parse_failure",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): Sacred "
                    "Ground's 'Whenever a spell or ability an opponent controls "
                    "causes a land to be put into your graveyard from the "
                    "battlefield' parses as an Unknown trigger mode (its return "
                    "is typed). Retires on the bump that types the ChangesZone "
                    "event"
                ),
                census=(
                    "1 hit / the legal corpus (Sacred Ground), MTGJSON "
                    "2026-10-17 @ phase v0.104.0, 2026-10-24"
                ),
                pins=("Sacred Ground",),
                gap=_land_to_graveyard_event_gap,
                match=_oracle_match(_LAND_TO_GRAVEYARD_RX),
                subject="land",
            ),
        )
    }
)


# ── artifacts_matter / enchantments_matter: the type references phase drops ──
# The lane reads every filter over artifacts / enchantments you control
# (``lanes.board_and_ramp._artifacts_enchantments_matter``); these are the
# clauses whose filter phase parks or loses, each the type population "you
# control" the lane would read (CR 301 / 303).
_YOUR_ARTIFACTS_RX = re.compile(
    r"\b(?:noncreature )?(?:artifacts?|artifact creatures?) you control\b"
    r"|\bif you control an artifact\b",
    re.IGNORECASE,
)
_YOUR_ENCHANTMENTS_RX = re.compile(
    r"\b(?:white )?enchantments? you control\b", re.IGNORECASE
)


def _your_artifacts_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _YOUR_ARTIFACTS_RX)


def _your_enchantments_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _YOUR_ENCHANTMENTS_RX)


# Windwright Mage's "as long as an artifact card is in your graveyard" parks as
# an Unrecognized condition, the reference only in the node's own ``text``.
_ARTIFACT_IN_GRAVEYARD_RX = re.compile(
    r"\ban artifact card is in your graveyard\b", re.IGNORECASE
)


def _artifact_graveyard_condition_gap(tree: ConceptTree) -> bool:
    return _unrecognized_says(tree, _ARTIFACT_IN_GRAVEYARD_RX)


# Soldevi Machinist's "Spend this mana only to activate abilities of artifacts"
# keeps ``ActivateOnly`` and drops the artifact (CR 106.6).
_ARTIFACT_ABILITY_MANA_RX = re.compile(
    r"\bspend this mana only to activate abilities of artifacts\b", re.IGNORECASE
)


def _activate_only_mana_without_type(tree: ConceptTree) -> bool:
    return any(
        tag_of(n) == "Mana"
        and "ActivateOnly" in mana_restrictions(n)
        and not mana_spell_type_restriction(n)
        for n in tree.iter_typed()
    )


# Estrid's Invocation's "You may have ~ enter as a copy of an enchantment you
# control" leaves only the granted upkeep trigger on its static (no copy node).
_ENTER_AS_ENCHANTMENT_COPY_RX = re.compile(
    r"\benter as a copy of an enchantment you control\b", re.IGNORECASE
)


def _no_copy_node(tree: ConceptTree) -> bool:
    return not tree.has_typed("BecomeCopy", "CopyTokenOf")


# Anrakyr the Traveller's "you may cast an artifact spell from your hand or
# graveyard by paying life equal to its mana value" parses as an EMPTY
# ``Unimplemented`` effect (no text survives).
_CAST_ARTIFACT_FOR_LIFE_RX = re.compile(
    r"\byou may cast an artifact spell from your hand or graveyard by paying life\b",
    re.IGNORECASE,
)


def _empty_effect_residue(tree: ConceptTree) -> bool:
    return tree.has_residue("empty")


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="your_artifacts_reference_parse_failure",
                key="artifacts_matter",
                kind="upstream_parse_failure",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): a clause "
                    "naming artifacts you control parks as a residue or a hollow "
                    "static — Assassin's Ink's 'costs {1} less to cast if you "
                    "control an artifact', Guardian Beast's noncreature-artifact "
                    "shield, Karn, Living Legacy's emblem tap cost, Phylactery "
                    "Lich's counter, Robobrain War Mind's energy count. Retires "
                    "per card as phase types the clause"
                ),
                census=(
                    "5 hits / the legal corpus (Assassin's Ink, Guardian Beast, "
                    "Karn, Living Legacy, Phylactery Lich, Robobrain War Mind), "
                    "MTGJSON 2026-10-17 @ phase v0.104.0, 2026-10-24"
                ),
                pins=(
                    "Assassin's Ink",
                    "Guardian Beast",
                    "Karn, Living Legacy",
                    "Phylactery Lich",
                    "Robobrain War Mind",
                ),
                gap=_your_artifacts_parked,
                match=_oracle_match(_YOUR_ARTIFACTS_RX),
            ),
            Bridge(
                bridge_id="your_enchantments_reference_parse_failure",
                key="enchantments_matter",
                kind="upstream_parse_failure",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): a clause "
                    "naming enchantments you control parks — Floodtide Serpent's "
                    "attack cost (a hollow static), Balduvian Shaman's text "
                    "change (a residue). Retires per card as phase types it"
                ),
                census=(
                    "2 hits / the legal corpus (Balduvian Shaman, Floodtide "
                    "Serpent), MTGJSON 2026-10-17 @ phase v0.104.0, 2026-10-24"
                ),
                pins=("Balduvian Shaman", "Floodtide Serpent"),
                gap=_your_enchantments_parked,
                match=_oracle_match(_YOUR_ENCHANTMENTS_RX),
            ),
            Bridge(
                bridge_id="artifact_graveyard_condition_unrecognized",
                key="artifacts_matter",
                kind="upstream_parse_failure",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): Windwright "
                    "Mage's 'as long as an artifact card is in your graveyard' "
                    "parks as an Unrecognized condition. Retires on the bump "
                    "that types the zone check"
                ),
                census=(
                    "1 hit / the legal corpus (Windwright Mage), MTGJSON "
                    "2026-10-17 @ phase v0.104.0, 2026-10-24"
                ),
                pins=("Windwright Mage",),
                gap=_artifact_graveyard_condition_gap,
                match=_artifact_graveyard_condition_gap,
            ),
            Bridge(
                bridge_id="artifact_ability_mana_type_dropped",
                key="artifacts_matter",
                kind="dropped_clause",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): Soldevi "
                    "Machinist's 'Spend this mana only to activate abilities of "
                    "artifacts' keeps ActivateOnly and drops 'of artifacts'. "
                    "Retires on the bump that types the source"
                ),
                census=(
                    "1 hit / the legal corpus (Soldevi Machinist), MTGJSON "
                    "2026-10-17 @ phase v0.104.0, 2026-10-24"
                ),
                pins=("Soldevi Machinist",),
                gap=_activate_only_mana_without_type,
                match=_oracle_match(_ARTIFACT_ABILITY_MANA_RX),
            ),
            Bridge(
                bridge_id="enchantment_copy_entry_dropped",
                key="enchantments_matter",
                kind="dropped_clause",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): Estrid's "
                    "Invocation's 'enter as a copy of an enchantment you control' "
                    "leaves no copy node beside its granted trigger. Retires on "
                    "the bump that types the clone entry (CR 707.9)"
                ),
                census=(
                    "1 hit / the legal corpus (Estrid's Invocation), MTGJSON "
                    "2026-10-17 @ phase v0.104.0, 2026-10-24"
                ),
                pins=("Estrid's Invocation",),
                gap=_no_copy_node,
                match=_oracle_match(_ENTER_AS_ENCHANTMENT_COPY_RX),
            ),
            Bridge(
                bridge_id="artifact_cast_permission_empty_effect",
                key="artifacts_matter",
                kind="upstream_parse_failure",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): Anrakyr the "
                    "Traveller's attack trigger 'you may cast an artifact spell "
                    "from your hand or graveyard by paying life equal to its mana "
                    "value' parses as an empty Unimplemented effect. Retires on "
                    "the bump that types the cast permission"
                ),
                census=(
                    "1 hit / the legal corpus (Anrakyr the Traveller), MTGJSON "
                    "2026-10-17 @ phase v0.104.0, 2026-10-24"
                ),
                pins=("Anrakyr the Traveller",),
                gap=_empty_effect_residue,
                match=_oracle_match(_CAST_ARTIFACT_FOR_LIFE_RX),
            ),
        )
    }
)


# ── permanent_recast reanimate / permanent_etb put: re-deliveries phase loses ──
# The self-ETB page reads a reanimation of a permanent card off a typed
# ``crosswalk.graveyard_recursion`` (``lanes.removal_tutors._recast_doer_
# subjects``); the permanents-entering page reads every put and token off the
# tree (``lanes.mana_and_wipes._battlefield_put``). These rows bridge the
# clauses phase parks, mistypes or drops.


def _no_graveyard_reanimation(tree: ConceptTree) -> bool:
    """No node puts a card from a graveyard onto the battlefield."""
    return not any(
        (hit := graveyard_recursion(n)) is not None and hit.dest == "battlefield"
        for n in tree.iter_typed()
    )


def _typeless_reanimation(tree: ConceptTree) -> bool:
    """A reanimation whose moved filter names no card type or subtype (the
    "creature cards" phase drops)."""
    return any(
        (hit := graveyard_recursion(n)) is not None
        and hit.dest == "battlefield"
        and not filter_core_types(hit.filter)
        and not filter_subtypes(hit.filter)
        for n in tree.iter_typed()
    )


# Custodi Soulcaller and Venerable Warsinger park the reanimation as an
# Unimplemented node carrying only its "where X is …" clause; Can't Stay Away,
# Vigor Mortis and Aberrant Return type the whole spell as a replacement.
_CREATURE_REANIMATION_RX = re.compile(
    r"\breturn target creature card (?:with mana value \S+ or less )?from your "
    r"graveyard to the battlefield\b"
    r"|\bput one, two, or three target creature cards from graveyards onto the "
    r"battlefield\b",
    re.IGNORECASE,
)
# Agadeem's Awakening's and Lich-Knights' Conquest's "creature cards", and
# Balthor's "black and all red creature cards", drop from the filter.
_TYPELESS_REANIMATION_RX = re.compile(
    r"\bcreature cards? from (?:your|their) graveyards? to the battlefield\b"
    r"|\bfrom your graveyard to the battlefield any number of target creature cards\b",
    re.IGNORECASE,
)


# Mirrormind Crown's token-copy replacement is a hollow static;
# Ruthless Radrat's squad keyword parks whole; Write into Being's "Manifest one
# of those cards", Become Anonymous's "cloak those cards", Araumi's granted
# encore (CR 702.141a), Violent Echoes' "empower Jace X" (CR 701.71a: it
# creates the Jace token) and Krovikan Vampire's "put that card onto the
# battlefield under your control" (the recovery stage marks it as the card's own)
# park.
_PARKED_TOKEN_OR_PUT_RX = re.compile(
    r"\binstead create that many tokens that are copies\b"
    r"|\bsquad—"
    r"|\bmanifest one of those cards\b|\bcloak those cards\b"
    r"|\bgains? encore\b|\bempower jace\b"
    r"|\bdied, put that card onto the battlefield under your control\b",
    re.IGNORECASE,
)


def _token_or_put_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _PARKED_TOKEN_OR_PUT_RX)


# Hide in Plain Sight's "cloak two of them" leaves a destination-less Dig.
_CLOAK_TWO_RX = re.compile(r"\bcloak two of them\b", re.IGNORECASE)


def _no_face_down_put(tree: ConceptTree) -> bool:
    return not tree.has_typed(*FACE_DOWN_PUT_TAGS)


# Venture Forth's "Put that card onto the battlefield" (the land its exile-until
# finds) leaves no node.
_VENTURE_FORTH_RX = re.compile(
    r"\buntil you exile a land card\. put that card onto the battlefield\b",
    re.IGNORECASE,
)


def _nothing_onto_the_battlefield(tree: ConceptTree) -> bool:
    return not any(
        getattr(n, "destination", None) == "Battlefield" for n in tree.iter_typed()
    )


# Bank Job's end-step "put it into your graveyard and create a Treasure token"
# parks with no text as a ``delayed_unplayed_exile_sweep`` residue.
_BANK_JOB_TREASURE_RX = re.compile(
    r"\bput it into your graveyard and create a treasure token\b", re.IGNORECASE
)


def _unplayed_exile_sweep_parked(tree: ConceptTree) -> bool:
    return tree.has_residue("delayed_unplayed_exile_sweep")


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="creature_reanimation_misparse",
                key="permanent_recast",
                kind="upstream_parse_failure",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): a creature "
                    "reanimation leaves no graveyard-to-battlefield node — Can't "
                    "Stay Away types the spell as a replacement (Aberrant Return "
                    "and Vigor Mortis did too, typed since v0.118.0; Custodi "
                    "Soulcaller's and Venerable Warsinger's 'mana value X or "
                    "less' returns, parked as where_x_binding residues, are read "
                    "by the recovery stage since 2026-11-25). Retires as phase "
                    "types the ChangeZone"
                ),
                census=(
                    "1 hit / the legal corpus (Can't Stay Away), MTGJSON "
                    "2026-11-24 @ phase v0.131.0, 2026-11-25"
                ),
                pins=("Can't Stay Away",),
                gap=_no_graveyard_reanimation,
                match=_oracle_match(_CREATURE_REANIMATION_RX),
                subject="reanimate",
            ),
            Bridge(
                bridge_id="reanimation_card_type_dropped",
                key="permanent_recast",
                kind="dropped_clause",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): 'creature "
                    "cards' drops from a reanimation's filter — Agadeem's "
                    "Awakening, Lich-Knights' Conquest, Balthor the Defiled (its "
                    "'and all red' too). Retires per card as the type lands"
                ),
                census=(
                    "3 hits / the legal corpus (Agadeem's Awakening, Balthor the "
                    "Defiled, Lich-Knights' Conquest), MTGJSON 2026-10-17 @ phase "
                    "v0.104.0, 2026-10-25"
                ),
                pins=(
                    "Agadeem's Awakening // Agadeem, the Undercrypt",
                    "Balthor the Defiled",
                    "Lich-Knights' Conquest",
                ),
                gap=_typeless_reanimation,
                match=_oracle_match(_TYPELESS_REANIMATION_RX),
                subject="reanimate",
            ),
            Bridge(
                bridge_id="permanent_entry_parse_failure",
                key="permanent_etb",
                kind="upstream_parse_failure",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): a token or a "
                    "face-down put parks — Mirrormind Crown's token-copy "
                    "replacement (a hollow "
                    "static), Ruthless Radrat's squad, Write into Being's "
                    "manifest, Become Anonymous's cloak, Araumi's granted encore, "
                    "Krovikan Vampire's put (Violent Echoes' empower Jace is "
                    "typed since v0.118.0). Retires per card"
                ),
                census=(
                    "6 hits / the legal corpus (Araumi of the Dead Tide, Become "
                    "Anonymous, Krovikan Vampire, Mirrormind Crown, Ruthless "
                    "Radrat, Write into Being), MTGJSON 2026-10-17 @ phase "
                    "v0.104.0, 2026-10-25"
                ),
                pins=(
                    "Araumi of the Dead Tide",
                    "Become Anonymous",
                    "Krovikan Vampire",
                    "Mirrormind Crown",
                    "Ruthless Radrat",
                    "Write into Being",
                ),
                gap=_token_or_put_parked,
                match=_oracle_match(_PARKED_TOKEN_OR_PUT_RX),
                subject="put",
            ),
            Bridge(
                bridge_id="cloak_dropped_from_dig",
                key="permanent_etb",
                kind="dropped_clause",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): Hide in Plain "
                    "Sight's 'cloak two of them' leaves a destination-less Dig. "
                    "Retires on the bump that types the cloak"
                ),
                census=(
                    "1 hit / the legal corpus (Hide in Plain Sight), MTGJSON "
                    "2026-10-17 @ phase v0.104.0, 2026-10-25"
                ),
                pins=("Hide in Plain Sight",),
                gap=_no_face_down_put,
                match=_oracle_match(_CLOAK_TWO_RX),
                subject="put",
            ),
            Bridge(
                bridge_id="exiled_land_put_dropped",
                key="permanent_etb",
                kind="dropped_clause",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): Venture "
                    "Forth's 'Put that card onto the battlefield' (the land its "
                    "exile-until finds) leaves no node. Retires on the bump that "
                    "types the put"
                ),
                census=(
                    "1 hit / the legal corpus (Venture Forth), MTGJSON 2026-10-17 "
                    "@ phase v0.104.0, 2026-10-25"
                ),
                pins=("Venture Forth",),
                gap=_nothing_onto_the_battlefield,
                match=_oracle_match(_VENTURE_FORTH_RX),
                subject="put",
            ),
            Bridge(
                bridge_id="treasure_empty_effect",
                key="permanent_etb",
                kind="upstream_parse_failure",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): Bank Job's "
                    "end-step 'put it into your graveyard and create a Treasure "
                    "token' parks textless (delayed_unplayed_exile_sweep). "
                    "Retires on the bump that types it"
                ),
                census=(
                    "1 hit / the legal corpus (Bank Job), MTGJSON 2026-10-17 @ "
                    "phase v0.104.0, 2026-10-25"
                ),
                pins=("Bank Job",),
                gap=_unplayed_exile_sweep_parked,
                match=_oracle_match(_BANK_JOB_TREASURE_RX),
                subject="put",
            ),
        )
    }
)


# ── Item (o): the pattern-free theme pages' parse gaps (2026-10-25) ──────────────
# A "where X is …" burn whose damage clause phase drops: only the binding
# survives, as a ``where_x_binding`` residue (Power Surge's "deals X damage to
# that player, where X is the number of untapped lands …").
_WHERE_X_PLAYER_BURN_RX = re.compile(
    r"\bdeals X damage to (?:that player|target opponent)\b[^.]*, where X is\b",
    re.IGNORECASE,
)
# Builder's Bane's "deals damage to each player equal to the number of artifacts
# they controlled …" parks whole as an ``unparsed_quantity`` residue.
_EACH_PLAYER_EQUAL_DAMAGE_RX = re.compile(
    r"\bdeal(?:s)? damage to each player equal to the number of\b", re.IGNORECASE
)


def _each_player_equal_damage_parked(tree: ConceptTree) -> bool:
    return _says(_EACH_PLAYER_EQUAL_DAMAGE_RX, tree.residues("unparsed_quantity"))


# Construction Arsonist's "that card perpetually … gains 'When you cast this
# spell, it deals 2 damage to each opponent'" parks as an ``unbound_subject``
# residue.
_GRANTED_CAST_GROUP_BURN_RX = re.compile(
    r"\bgains \"when you cast this spell, it deals \d+ damage to each opponent\b",
    re.IGNORECASE,
)


def _granted_cast_group_burn_parked(tree: ConceptTree) -> bool:
    return _says(_GRANTED_CAST_GROUP_BURN_RX, tree.residues("unbound_subject"))


# "Permanents you control gain hexproof and indestructible" bound to the player
# (Flare of Fortitude: ``affected: Controller``), and "Equipped creatures you
# control gain indestructible" with its controller dropped (Resistance Reunited):
# a team indestructible grant phase misbinds.
_TEAM_INDESTRUCTIBLE_RX = re.compile(
    r"\b(?:permanents|equipped creatures) you control gain [^.]*\bindestructible\b",
    re.IGNORECASE,
)


def _misbound_indestructible_grant(tree: ConceptTree) -> bool:
    for unit in tree.iter_units():
        for sdef in unit.static_defs():
            affected = getattr(sdef, "affected", None)
            misbound = tag_of(affected) == "Controller" or (
                tag_of(affected) == "Typed" and filter_controller(affected) is None
            )
            if misbound and any(
                protective_keyword(mod) == "indestructible"
                for mod in getattr(sdef, "modifications", None) or ()
            ):
                return True
    return False


# Thunderbond Vanguard's "Each creature token you control enters as a copy of ~"
# fails the static parser (a ``static_structure`` residue); Mirrormind Crown's
# "you may instead create that many tokens that are copies of equipped creature"
# is a hollow static.
_TOKENS_AS_COPIES_RX = re.compile(
    r"\beach creature token you control enters as a copy of\b"
    r"|\binstead create that many tokens that are copies of equipped creature\b",
    re.IGNORECASE,
)


def _tokens_as_copies_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _TOKENS_AS_COPIES_RX)


# War's Toll's "all creatures that opponent controls attack if able" and Public
# Enemy's "All creatures attack enchanted creature's controller each combat if
# able" fail phase's effect / static parsers.
_ALL_CREATURES_ATTACK_RX = re.compile(
    r"\ball creatures (?:that opponent controls )?attack\b[^.]*\bif able\b",
    re.IGNORECASE,
)


def _all_creatures_attack_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _ALL_CREATURES_ATTACK_RX)


# A cost that returns a creature you control to its owner's hand, which phase
# drops: an additional cost (Familiar's Ruse), a kicker (Arctic Merfolk), a
# splice cost (Veil of Secrecy).
_RETURN_COST_RX = re.compile(
    r"splice onto arcane\W+"
    r"return (?:a|an) (?:blue )?creature you control to its owner's hand",
    re.IGNORECASE,
)


def _no_return_to_hand(tree: ConceptTree) -> bool:
    return not tree.has_typed("ReturnToHand")


# Escape Detection's "Freerunning—Return a blue creature you control to its
# owner's hand" parks as an ``unrecognized_clause_head`` residue.
_FREERUNNING_RETURN_RX = re.compile(
    r"\bfreerunning\W+return (?:a|an) [^.]*creature you control to its owner's hand\b",
    re.IGNORECASE,
)


def _freerunning_return_parked(tree: ConceptTree) -> bool:
    return _says(_FREERUNNING_RETURN_RX, tree.residues("unrecognized_clause_head"))


# Malik, Grim Manipulator's "you and target opponent each secretly choose a
# creature that player controls. Then those choices are revealed, and that
# player sacrifices those creatures": phase v0.118.0 parks the choice as an
# ``unrecognized_clause_head`` residue, so the ``Sacrifice`` of the chosen set
# names no player — though the targeted opponent is who sacrifices (CR 701.21a:
# a player sacrifices only a permanent they control).
_SECRET_CHOICE_EDICT_RX = re.compile(
    r"\btarget opponent each secretly choose an? creature that player controls\b",
    re.IGNORECASE,
)


def _secret_choice_edict_parked(tree: ConceptTree) -> bool:
    return _says(_SECRET_CHOICE_EDICT_RX, tree.residues("unrecognized_clause_head"))


# Desolation's "each player who tapped a land for mana this turn sacrifices a land
# of their choice": phase v0.133.0 parks the clause as an ``unbound_subject``
# residue, and the links read a parked sacrifice of creatures only, so no edict
# link carries it (``links.labels.edicts``) — though every player it names
# sacrifices a land they pick (CR 701.21a, 101.4).
_TAPPED_LAND_EDICT_RX = re.compile(
    r"\bwho tapped a land for mana this turn sacrifices a land\b",
    re.IGNORECASE,
)


def _tapped_land_edict_parked(tree: ConceptTree) -> bool:
    return _says(_TAPPED_LAND_EDICT_RX, tree.residues("unbound_subject"))


# Choice of Damnations' "that player sacrifices all but that many permanents of
# their choice" (its ruling: "that opponent chooses that many permanents and then
# sacrifices the rest"): phase v0.133.0 types the sacrifice as one permanent of
# no type, so no leave link names a permanent and no edict link carries it.
_ALL_BUT_THAT_MANY_RX = re.compile(
    r"\bsacrifices all but that many permanents of their choice\b", re.IGNORECASE
)


def _untyped_sacrifice_of_another(tree: ConceptTree) -> bool:
    """A ``Sacrifice`` of a filter naming no card type whose player is another
    one (its controller is no ``You``), on a card with no edict link."""
    from mtg_utils._analysis.links.labels import edict_links

    return any(
        tag_of(c.node) == "Sacrifice"
        and tag_of(filt := effect_filter(c.node)) == "Typed"
        and not filter_core_types(filt)
        and filter_controller(filt) not in (None, "You")
        for c in tree.iter_concepts()
    ) and not edict_links(tree)


# All Hallow's Eve's "each player returns all creature cards from their graveyard
# to the battlefield" parks inside an ``unparsed_condition`` residue.
_MASS_REANIMATION_RX = re.compile(
    r"\beach player returns all creature cards from their graveyard to the "
    r"battlefield\b",
    re.IGNORECASE,
)


def _mass_reanimation_parked(tree: ConceptTree) -> bool:
    return _says(_MASS_REANIMATION_RX, tree.residues("unparsed_condition"))


# Commander Liara Portyr's "spells you cast from exile this turn cost {X} less"
# parks as an ``unparsed_quantity`` residue.
_EXILE_CAST_DISCOUNT_RX = re.compile(
    r"\bspells you cast from exile this turn cost \{X\} less\b", re.IGNORECASE
)


def _exile_cast_discount_parked(tree: ConceptTree) -> bool:
    return _says(_EXILE_CAST_DISCOUNT_RX, tree.residues("unparsed_quantity"))


# Catastrophe's "Destroy all lands or all creatures" keeps only the lands branch.
_LANDS_OR_CREATURES_SWEEP_RX = re.compile(
    r"\bdestroy all lands or all creatures\b", re.IGNORECASE
)


def _no_creature_destroy_all(tree: ConceptTree) -> bool:
    return not any(
        tag_of(c.node) == "DestroyAll"
        and "Creature" in filter_core_types(effect_filter(c.node))
        for c in tree.iter_concepts()
    )


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="where_x_player_burn_dropped",
                key="direct_damage",
                kind="dropped_clause",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): a 'deals X "
                    "damage to that player / target opponent, where X is …' burn "
                    "keeps only the where_x_binding residue, its damage clause "
                    "dropped. The recovery stage reads the burn from the "
                    "binding's sentence since 2026-11-25 (Dwarven Shrine, Power "
                    "Surge, Psychic Allergy); Concert Kaboomist's 'is turned face "
                    "up' twin stays out of that read. Retires on the bump that "
                    "types the damage"
                ),
                census=(
                    "1 hit / the legal corpus's where-X player burns no read "
                    "serves (Concert Kaboomist), MTGJSON 2026-11-24 @ phase "
                    "v0.131.0, 2026-11-25"
                ),
                pins=("Concert Kaboomist",),
                gap=_no_player_reaching_damage_node,
                match=_oracle_match(_WHERE_X_PLAYER_BURN_RX),
            ),
            Bridge(
                bridge_id="each_player_equal_damage_parse_failure",
                key="direct_damage",
                kind="upstream_parse_failure",
                todo=_residue_todo(
                    "Builder's Bane's 'deals damage to each player equal to the "
                    "number of artifacts they controlled'",
                    "unparsed_quantity",
                ),
                census=(
                    "1 hit / the legal corpus (Builder's Bane), MTGJSON 2026-10-17 "
                    "@ phase v0.104.0, 2026-10-25"
                ),
                pins=("Builder's Bane",),
                gap=_each_player_equal_damage_parked,
                match=_each_player_equal_damage_parked,
            ),
            Bridge(
                bridge_id="granted_cast_group_burn_parse_failure",
                key="direct_damage",
                kind="upstream_parse_failure",
                todo=_residue_todo(
                    "Construction Arsonist's perpetual 'When you cast this spell, "
                    "it deals 2 damage to each opponent' grant",
                    "unbound_subject",
                ),
                census=(
                    "1 hit / the legal corpus (Construction Arsonist), MTGJSON "
                    "2026-10-17 @ phase v0.104.0, 2026-10-25"
                ),
                pins=("Construction Arsonist",),
                gap=_granted_cast_group_burn_parked,
                match=_granted_cast_group_burn_parked,
                subject="each_opponent",
            ),
            Bridge(
                bridge_id="team_indestructible_misbound",
                key="board_protection",
                kind="upstream_parse_failure",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): a team "
                    "indestructible grant with its controller dropped (Resistance "
                    "Reunited's 'Equipped creatures you control'; Flare of "
                    "Fortitude's grant bound to the player is typed right since "
                    "v0.118.0). Retires per card"
                ),
                census=(
                    "1 hit / the legal corpus (Resistance Reunited), MTGJSON "
                    "2026-10-17 @ phase v0.104.0, 2026-10-25"
                ),
                pins=("Resistance Reunited",),
                gap=_misbound_indestructible_grant,
                match=_oracle_match(_TEAM_INDESTRUCTIBLE_RX),
                subject="indestructible",
            ),
            Bridge(
                bridge_id="tokens_as_copies_parse_failure",
                key="token_copy_makers",
                kind="upstream_parse_failure",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): Thunderbond "
                    "Vanguard's 'Each creature token you control enters as a copy "
                    "of ~' fails the static parser and Mirrormind Crown's token-"
                    "copy replacement is a hollow static. Retires per card"
                ),
                census=(
                    "2 hits / the legal corpus (Mirrormind Crown, Thunderbond "
                    "Vanguard), MTGJSON 2026-10-17 @ phase v0.104.0, 2026-10-25"
                ),
                pins=("Mirrormind Crown", "Thunderbond Vanguard"),
                gap=_tokens_as_copies_parked,
                match=_tokens_as_copies_parked,
            ),
            Bridge(
                bridge_id="enchantment_copy_entry_dropped_copy",
                key="copy_permanent",
                kind="dropped_clause",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): Estrid's "
                    "Invocation's 'enter as a copy of an enchantment you control' "
                    "leaves no copy node beside its granted trigger. Retires on "
                    "the bump that types the clone entry (CR 707.5)"
                ),
                census=(
                    "1 hit / the legal corpus (Estrid's Invocation), MTGJSON "
                    "2026-10-17 @ phase v0.104.0, 2026-10-25"
                ),
                pins=("Estrid's Invocation",),
                gap=_no_copy_node,
                match=_oracle_match(_ENTER_AS_ENCHANTMENT_COPY_RX),
            ),
            Bridge(
                bridge_id="all_creatures_attack_parse_failure",
                key="forced_attack",
                kind="upstream_parse_failure",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): War's Toll's "
                    "'all creatures that opponent controls attack if able' and "
                    "Public Enemy's 'All creatures attack enchanted creature's "
                    "controller each combat if able' fail the effect / static "
                    "parsers. Retires per card"
                ),
                census=(
                    "2 hits / the legal corpus (Public Enemy, War's Toll), MTGJSON "
                    "2026-10-17 @ phase v0.104.0, 2026-10-25"
                ),
                pins=("Public Enemy", "War's Toll"),
                gap=_all_creatures_attack_parked,
                match=_all_creatures_attack_parked,
                scope="any",
                subject="others",
            ),
            Bridge(
                bridge_id="creature_return_cost_dropped",
                key="permanent_recast",
                kind="dropped_clause",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): a splice "
                    "cost that returns a creature you control to hand leaves no "
                    "node (Veil of Secrecy). The additional-cost and kicker forms "
                    "(Familiar's Ruse, Arctic Merfolk) graduated 2026-11-01: phase "
                    "types their ReturnToHand cost, which the additional-cost walk "
                    "now keeps. Retires per card"
                ),
                census=(
                    "1 hit / the legal corpus (Veil of Secrecy), MTGJSON "
                    "2026-10-17 @ phase v0.118.0, 2026-11-01"
                ),
                pins=("Veil of Secrecy",),
                gap=_no_return_to_hand,
                match=_oracle_match(_RETURN_COST_RX),
                subject="replay",
            ),
            Bridge(
                bridge_id="freerunning_return_parse_failure",
                key="permanent_recast",
                kind="upstream_parse_failure",
                todo=_residue_todo(
                    "Escape Detection's 'Freerunning—Return a blue creature you "
                    "control to its owner's hand'",
                    "unrecognized_clause_head",
                ),
                census=(
                    "1 hit / the legal corpus (Escape Detection), MTGJSON "
                    "2026-10-17 @ phase v0.104.0, 2026-10-25"
                ),
                pins=("Escape Detection",),
                gap=_freerunning_return_parked,
                match=_freerunning_return_parked,
                subject="replay",
            ),
            Bridge(
                bridge_id="secret_choice_edict_parse_failure",
                key="edict_makers",
                kind="upstream_parse_failure",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): Malik, Grim "
                    "Manipulator's 'you and target opponent each secretly choose "
                    "a creature that player controls' parks as "
                    "unrecognized_clause_head, so the Sacrifice of the chosen set "
                    "names no player; retires on the bump that types the choice"
                ),
                census=(
                    "1 hit / the legal corpus (Malik, Grim Manipulator), MTGJSON "
                    "@ phase v0.118.0, 2026-10-31"
                ),
                pins=("Malik, Grim Manipulator",),
                gap=_secret_choice_edict_parked,
                match=_secret_choice_edict_parked,
                scope="opponents",
            ),
            Bridge(
                bridge_id="tapped_land_edict_parse_failure",
                key="edict_makers",
                kind="upstream_parse_failure",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): Desolation's "
                    "'each player who tapped a land for mana this turn sacrifices "
                    "a land of their choice' parks as unbound_subject, so no edict "
                    "link carries it; retires on the bump that types the sacrifice "
                    "with its per-player condition (or once the links read a parked "
                    "land sacrifice)"
                ),
                census=(
                    "1 hit / the legal corpus (Desolation), MTGJSON @ phase "
                    "v0.133.0, 2026-12-11"
                ),
                pins=("Desolation",),
                gap=_tapped_land_edict_parked,
                match=_tapped_land_edict_parked,
                scope="each",
            ),
            *_with_crime_twin(
                Bridge(
                    bridge_id="all_but_that_many_sacrifice_misparse",
                    key="edict_makers",
                    kind="upstream_parse_failure",
                    todo=(
                        "upstream phase-rs report candidate (Dan posts): Choice of "
                        "Damnations' 'sacrifices all but that many permanents of their "
                        "choice' parses as a Sacrifice of one permanent of no type; "
                        "retires on the bump that types the keep-N "
                        "(ChooseAndSacrificeRest), which the edict key leaves to "
                        "keep_n_wrath (task B-3's adjudication)"
                    ),
                    census=(
                        "1 hit / the legal corpus (Choice of Damnations), MTGJSON @ "
                        "phase v0.133.0, 2026-12-11"
                    ),
                    pins=("Choice of Damnations",),
                    gap=_untyped_sacrifice_of_another,
                    match=_oracle_match(_ALL_BUT_THAT_MANY_RX),
                    scope="opponents",
                ),
            ),
            Bridge(
                bridge_id="mass_reanimation_parse_failure",
                key="reanimator",
                kind="upstream_parse_failure",
                todo=_residue_todo(
                    "All Hallow's Eve's 'each player returns all creature cards "
                    "from their graveyard to the battlefield'",
                    "unparsed_condition",
                ),
                census=(
                    "1 hit / the legal corpus (All Hallow's Eve), MTGJSON "
                    "2026-10-17 @ phase v0.104.0, 2026-10-25"
                ),
                pins=("All Hallow's Eve",),
                gap=_mass_reanimation_parked,
                match=_mass_reanimation_parked,
            ),
            Bridge(
                bridge_id="exile_cast_discount_parse_failure",
                key="cast_from_exile",
                kind="upstream_parse_failure",
                todo=_residue_todo(
                    "Commander Liara Portyr's 'spells you cast from exile this "
                    "turn cost {X} less'",
                    "unparsed_quantity",
                ),
                census=(
                    "1 hit / the legal corpus (Commander Liara Portyr), MTGJSON "
                    "2026-10-17 @ phase v0.104.0, 2026-10-25"
                ),
                pins=("Commander Liara Portyr",),
                gap=_exile_cast_discount_parked,
                match=_exile_cast_discount_parked,
                subject="payoff",
            ),
            Bridge(
                bridge_id="creature_sweep_branch_dropped",
                key="mass_removal",
                kind="dropped_clause",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): Catastrophe's "
                    "'Destroy all lands or all creatures' keeps only the lands "
                    "branch. Retires on the bump that types the choice"
                ),
                census=(
                    "1 hit / the legal corpus (Catastrophe), MTGJSON 2026-10-17 @ "
                    "phase v0.104.0, 2026-10-25"
                ),
                pins=("Catastrophe",),
                gap=_no_creature_destroy_all,
                match=_oracle_match(_LANDS_OR_CREATURES_SWEEP_RX),
                subject="creature",
            ),
        )
    }
)


# A shield keyword given to a creature or permanent of yours that phase parks:
# Maze's Mantle's "that creature gains hexproof" (an intervening-if), Outmuscle's
# adamant "the creature you control gains indestructible", Guardian Archon's
# "target permanent you control … gain protection from the chosen player", Jade Orb
# of Dragonkind's Dragon spell that "gains hexproof".
_PARKED_PROTECTIVE_GRANT_RX = re.compile(
    r"\bthat creature gains hexproof until end of turn\b"
    r"|\bthe creature you control gains indestructible\b"
    r"|\btarget permanent you control each gain protection from the chosen player\b"
    r"|\bdragon creature spell, it enters with [^.]*\band gains hexproof\b",
    re.IGNORECASE,
)


def _protective_grant_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _PARKED_PROTECTIVE_GRANT_RX)


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="protection_grant_parked",
                key="protection_grant",
                kind="upstream_parse_failure",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): a shield "
                    "keyword given to one of your permanents parks — Maze's "
                    "Mantle's intervening-if hexproof, Outmuscle's adamant "
                    "indestructible, Guardian Archon's protection from the chosen "
                    "player, Jade Orb of Dragonkind's hexproof Dragon. Retires per "
                    "card"
                ),
                census=(
                    "4 hits / the legal corpus (Guardian Archon, Jade Orb of "
                    "Dragonkind, Maze's Mantle, Outmuscle), MTGJSON 2026-10-17 @ "
                    "phase v0.104.0, 2026-10-25"
                ),
                pins=(
                    "Guardian Archon",
                    "Jade Orb of Dragonkind",
                    "Maze's Mantle",
                    "Outmuscle",
                ),
                gap=_protective_grant_parked,
                match=_protective_grant_parked,
            ),
        )
    }
)


# Grave Scrabbler's enters trigger "if its madness cost was paid, you may return
# target creature card from a graveyard to its owner's hand" parks as an
# ``unparsed_condition`` residue.
_MADNESS_PAID_RETURN_RX = re.compile(
    r"\bif its madness cost was paid, you may return target creature card from a "
    r"graveyard\b",
    re.IGNORECASE,
)


def _madness_paid_return_parked(tree: ConceptTree) -> bool:
    return _says(_MADNESS_PAID_RETURN_RX, tree.residues("unparsed_condition"))


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="madness_paid_etb_return_parse_failure",
                key="self_etb_payload",
                kind="upstream_parse_failure",
                todo=_residue_todo(
                    "Grave Scrabbler's enters trigger 'if its madness cost was "
                    "paid, you may return target creature card'",
                    "unparsed_condition",
                ),
                census=(
                    "1 hit / the legal corpus (Grave Scrabbler), MTGJSON "
                    "2026-10-17 @ phase v0.104.0, 2026-10-25"
                ),
                pins=("Grave Scrabbler",),
                gap=_madness_paid_return_parked,
                match=_madness_paid_return_parked,
            ),
        )
    }
)


# Necromancy's "When ~ enters, if it's on the battlefield, it becomes an Aura …
# Put target creature card from a graveyard onto the battlefield under your
# control" parks whole as a ``granter_reference_unreached`` residue.
_AURA_REANIMATION_ETB_RX = re.compile(
    r"\bwhen ~ enters, if it's on the battlefield, it becomes an aura\b[^.]*\."
    r"\W*put target creature card from a graveyard onto the battlefield\b",
    re.IGNORECASE,
)


def _aura_reanimation_etb_parked(tree: ConceptTree) -> bool:
    return _says(_AURA_REANIMATION_ETB_RX, tree.residues("granter_reference_unreached"))


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="aura_reanimation_etb_parse_failure",
                key="self_etb_payload",
                kind="upstream_parse_failure",
                todo=_residue_todo(
                    "Necromancy's enters trigger (it becomes an Aura and puts a "
                    "creature card from a graveyard onto the battlefield)",
                    "granter_reference_unreached",
                ),
                census=(
                    "1 hit / the legal corpus (Necromancy), MTGJSON 2026-10-17 @ "
                    "phase v0.104.0, 2026-10-25"
                ),
                pins=("Necromancy",),
                gap=_aura_reanimation_etb_parked,
                match=_aura_reanimation_etb_parked,
            ),
        )
    }
)


# Thrasher Brute's "Whenever this creature or another Warrior your team controls
# enters, target opponent loses 1 life" parks as an ``Unknown`` trigger mode.
_TEAM_ENTERS_SELF_RX = re.compile(
    r"\bwhenever ~ or another \w+ your team controls enters\b", re.IGNORECASE
)


def _team_enters_watcher_parked(tree: ConceptTree) -> bool:
    return _says(_TEAM_ENTERS_SELF_RX, tree.unknown_trigger_modes())


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="team_enters_watcher_parse_failure",
                key="self_etb_payload",
                kind="upstream_parse_failure",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): Thrasher "
                    "Brute's 'Whenever ~ or another Warrior your team controls "
                    "enters' parks as an Unknown trigger mode. Retires on the bump "
                    "that types the 2HG team watcher"
                ),
                census=(
                    "1 hit / the legal corpus (Thrasher Brute), MTGJSON 2026-10-17 "
                    "@ phase v0.104.0, 2026-10-25"
                ),
                pins=("Thrasher Brute",),
                gap=_team_enters_watcher_parked,
                match=_team_enters_watcher_parked,
            ),
        )
    }
)


# A team boost whose amount phase can't bind, so the boost goes with it:
# Candlekeep Inspiration's "creatures you control have base power and toughness
# X/X, where X is the number of cards you own in exile and in your graveyard
# that are instant cards …" parks whole as an ``unparsed_quantity`` residue.
# (Huntmaster Liger's mutate-count team pump, a ``where_x_binding`` residue, is
# rewritten as a typed ``PumpAll`` by ``misparsed_shapes`` since 2026-11-25.)
_TEAM_BASE_PT_X_RX = re.compile(
    r"^creatures you control have base power and toughness X/X\b", re.IGNORECASE
)


def _team_base_pt_parked(tree: ConceptTree) -> bool:
    return _says(_TEAM_BASE_PT_X_RX, tree.residues("unparsed_quantity"))


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="team_base_pt_quantity_parse_failure",
                key="team_boost_or_grant",
                subject="base_pt",
                kind="upstream_parse_failure",
                todo=(
                    "upstream phase-rs report candidate (Dan posts): Candlekeep "
                    "Inspiration's team base-P/T set parks whole on its X (cards "
                    "you own in exile and in your graveyard that are instants, "
                    "sorceries or have an Adventure). Retires on the bump that "
                    "binds the count"
                ),
                census=(
                    "1 hit / the legal corpus (Candlekeep Inspiration), MTGJSON "
                    "2026-10-17 @ phase v0.104.0, 2026-10-25"
                ),
                pins=("Candlekeep Inspiration",),
                gap=_team_base_pt_parked,
                match=_team_base_pt_parked,
            ),
        )
    }
)


# ── Item (o), second pass: the misparses the last pattern pages lose (2026-10-25) ─
# Each row keeps a real member of a now pattern-free theme page served until a pin
# bump types its clause; the reads it would otherwise ride are named per row.

# A "create two / X … creature tokens" clause phase parks whole (an intervening-if
# or a where-X amount — Regna, the Redeemer; Vren, the Relentless): the
# mass_token_makers read (``crosswalk.makes_creature_tokens_at_once``) needs its
# typed Token count.
_MASS_TOKEN_RX = re.compile(
    r"\bcreate (?:two|three|four|five|six|seven|eight|nine|ten|x|\d{2,}) "
    r"[^.\"]*creature tokens?\b",
    re.IGNORECASE,
)


def _mass_token_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _MASS_TOKEN_RX)


# Commence the Endgame's "amass Zombies X": phase drops the amass clause (the
# amass_makers keyword fallback keeps the key, not the Army's Zombie type, CR
# 701.47a).
_AMASS_ZOMBIES_RX = re.compile(r"\bamass Zombies\b", re.IGNORECASE)


def _no_amass_node(tree: ConceptTree) -> bool:
    return not tree.has_typed("Amass")


# Power-as-damage clauses phase loses: Combo Attack's "two target creatures your
# team controls each deal damage equal to their power to target creature" parks
# whole, and Widespread Brutality's "the Army you amassed deals damage equal to
# its power to each non-Army creature" leaves no node at all.
_TEAM_POWER_BITE_RX = re.compile(
    r"\beach deal damage equal to their power to target creature\b", re.IGNORECASE
)
_ARMY_POWER_BITE_RX = re.compile(
    r"\bthe Army you amassed deals damage equal to its power\b", re.IGNORECASE
)


def _team_power_bite_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _TEAM_POWER_BITE_RX)


def _no_power_damage_node(tree: ConceptTree) -> bool:
    return not any(is_power_damage(n) for n in tree.iter_typed())


# Anthem of Rakdos's hellbent "if a source you control would deal damage …, it
# deals double that damage … instead" stays a hollow static.
_HELLBENT_DOUBLE_RX = re.compile(r"\bit deals double that damage\b", re.IGNORECASE)


def _hellbent_double_hollow(tree: ConceptTree) -> bool:
    return _hollow_static_says(tree, _HELLBENT_DOUBLE_RX)


# Double strike handed to creatures of yours in clauses phase parks or loses:
# Sylvia Brightspear's "Dragons your team controls have double strike" (a
# static_structure residue), Aradesh's "the creature that attacked gains double
# strike", Sigarda's Vanguard's chosen creatures (the "choose any number of
# creatures with different powers" clause parked, so the grant has no target),
# Jin Sakai's modal "It gains double strike" (dropped behind a parked
# intervening-if), Urdnan's "it gains double strike … instead".
_PARKED_DOUBLE_STRIKE_RX = re.compile(
    r"\b(?:your team controls have|the creature that attacked gains) "
    r"double strike\b",
    re.IGNORECASE,
)
_CHOSEN_CREATURES_RX = re.compile(
    r"\bchoose (?:any number of )?creatures with different powers\b", re.IGNORECASE
)
_LONE_ATTACKER_DOUBLE_STRIKE_RX = re.compile(
    r"\bif no other creatures are attacking that player\b[^•]*•[^•]*\bit gains "
    r"double strike\b",
    re.IGNORECASE,
)
_PARKED_TARGET_DOUBLE_STRIKE_RX = re.compile(
    r"\bit gains double strike\b[^.]*\binstead\b", re.IGNORECASE
)
_THAT_CREATURE_DOUBLE_STRIKE_RX = re.compile(
    r"\bthat creature gains double strike\b", re.IGNORECASE
)
_TARGET_GAINS_DOUBLE_STRIKE_RX = re.compile(
    r"\btarget creature gains double strike\b", re.IGNORECASE
)


def _double_strike_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _PARKED_DOUBLE_STRIKE_RX)


# An aftermath half phase emits no record for (CR 702.127a: a half cast from
# the graveyard) whose instruction is a bulk draw: "Draw two cards" (Spring //
# Mind), "Draw two cards, then discard two cards" (Farm // Market), "Discard
# any number of cards, then draw that many cards" (Leave // Chance), "Draw a
# card for each creature you control with power 3 or greater" (Mouth // Feed)
# — your own draw — and "Each player … draws seven cards" (Commit // Memory).
_FACE_BULK_DRAW_RX = re.compile(
    r"(?<!s )\bdraw (?:two|three|four|five|six|seven|x|that many) cards\b"
    r"|\bdraw a card for each\b",
    re.IGNORECASE,
)
_FACE_EACH_PLAYER_DRAW_RX = re.compile(
    r"\beach player\b[^.]*\bdraws (?:two|three|four|five|six|seven) cards\b",
    re.IGNORECASE,
)


def _chosen_creatures_parked(tree: ConceptTree) -> bool:
    """The parked "choose any number of creatures with different powers" whose
    typed follow-up grants double strike (Sigarda's Vanguard's "Those creatures
    gain double strike"). The choice parks alike on Sigardian Zealot, whose
    chosen creatures gain vigilance: the keyword is read off the typed grant,
    never assumed from the choice."""
    return _parked_says(tree, _CHOSEN_CREATURES_RX) and not _no_double_strike_grant(
        tree
    )


def _no_double_strike_grant(tree: ConceptTree) -> bool:
    return not any(
        tag_of(n) == "AddKeyword" and mod_keyword_name(n) == "DoubleStrike"
        for n in tree.iter_typed()
    )


def _target_double_strike_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _PARKED_TARGET_DOUBLE_STRIKE_RX)


# Violent Urge's delirium clause "that creature gains double strike" is its own
# ability unit phase leaves with a back-reference and no target, so no thread
# reaches the spell's target.
def _orphan_double_strike_grant(tree: ConceptTree) -> bool:
    return any(
        tag_of(getattr(sdef, "affected", None)) == "ParentTarget"
        and any(
            mod_keyword_name(mod) == "DoubleStrike"
            for mod in getattr(sdef, "modifications", None) or ()
        )
        and not unit_keyword_grants(unit)
        for unit in tree.iter_units()
        for sdef in unit.static_defs()
    )


# Become Brutes's "For each of those creatures, create a Monster Role token attached
# to it" parks as an unparsed_quantity residue (CR 303.7: a Role is an Aura).
_ROLE_ATTACHED_RX = re.compile(
    r"\bcreate an? \w+ Role token attached to\b", re.IGNORECASE
)


def _role_attach_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _ROLE_ATTACHED_RX)


# Howl of the Hunt's "When this Aura enters, if enchanted creature is a Wolf or
# Werewolf, untap that creature": phase binds "that creature" as a back-reference
# with no target in its unit, not the enchanted creature.
_AURA_UNTAP_THAT_RX = re.compile(
    r"\bif enchanted creature is an? [^.,]+, untap that creature\b", re.IGNORECASE
)


def _orphan_untap_back_reference(tree: ConceptTree) -> bool:
    return any(
        tag_of(n) == "SetTapState"
        and settap_state(n) == "Untap"
        and tag_of(getattr(n, "target", None)) == "ParentTarget"
        and root_target_filter(unit) is None
        for unit in tree.iter_units()
        for n in unit.iter_typed()
    )


# Single-target grants phase parks or misreads: Barbarian Guides's "gains snow
# landwalk of the chosen type" (parked), Phyrexian Splicer's "another target
# creature gains it" (parked beside its keyword choice), and Sokrates, Athenian
# Teacher's quoted "If this creature would deal combat damage to a player,
# prevent that damage …" (read as a token replacement).
_PARKED_LANDWALK_GRANT_RX = re.compile(
    r"\bgains? snow landwalk of the chosen type\b", re.IGNORECASE
)
_SPLICE_GRANT_RX = re.compile(r"\banother target creature gains it\b", re.IGNORECASE)
_QUOTED_PREVENT_GRANT_RX = re.compile(
    r"\btarget creature gains \"if this creature would deal combat damage\b",
    re.IGNORECASE,
)


def _landwalk_grant_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _PARKED_LANDWALK_GRANT_RX)


def _splice_grant_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _SPLICE_GRANT_RX)


def _quoted_grant_read_as_token_replacement(tree: ConceptTree) -> bool:
    return any(
        tag_of(n) == "AddTargetReplacement"
        and tag_of(getattr(n, "target", None)) == "None"
        for n in tree.iter_typed()
    )


def _item_o_census(*hits: str) -> str:
    """A row's census line: its hits over the legal corpus at this pass's bulk
    and pin."""
    n = len(hits)
    return (
        f"{n} hit{'s' if n != 1 else ''} / the legal corpus ({', '.join(hits)}), "
        "MTGJSON 2026-10-17 @ phase v0.104.0, 2026-10-25"
    )


def _upstream(what: str) -> str:
    return f"upstream phase-rs report candidate (Dan posts): {what}"


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="mass_token_clause_parked",
                key="mass_token_makers",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "a 'create two / X … creature tokens' clause behind an "
                    "intervening-if or a where-X amount parks whole. Retires on the "
                    "bump that types the Token and its count"
                ),
                census=_item_o_census(
                    "Call the Coppercoats",
                    "Comet, Stellar Pup",
                    "Drowner of Truth // Drowned Jungle",
                    "Hazezon Tamar",
                    "Nantuko Shrine",
                    "Notorious Throng",
                    "Regna, the Redeemer",
                    "Tangled Colony",
                    "Undercellar Sweep",
                    "Vault 12: The Necropolis",
                    "Vren, the Relentless",
                ),
                pins=(
                    "Call the Coppercoats",
                    "Drowner of Truth // Drowned Jungle",
                    "Hazezon Tamar",
                    "Notorious Throng",
                    "Regna, the Redeemer",
                    "Tangled Colony",
                    "Undercellar Sweep",
                    "Vault 12: The Necropolis",
                    # Vren, the Relentless graduated at phase v0.131.0: its Rat
                    # Token's where-X count is a typed ZoneChangeCountThisTurn.
                ),
                gap=_mass_token_parked,
                match=_mass_token_parked,
            ),
            Bridge(
                bridge_id="amass_zombies_dropped",
                key="token_maker",
                subject="Zombie",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "Commence the Endgame's 'amass Zombies X' leaves no Amass node "
                    "(dropped through v0.104.0, the whole line a residue since "
                    "v0.118.0; amass_makers' keyword fallback keeps the key, not "
                    "the Army's type). Retires on the bump that types the amass"
                ),
                census=_item_o_census("Commence the Endgame"),
                pins=("Commence the Endgame",),
                gap=_no_amass_node,
                match=_oracle_match(_AMASS_ZOMBIES_RX),
            ),
            Bridge(
                bridge_id="team_power_bite_parked",
                key="damage_equal_power",
                subject="creature",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "Combo Attack's 'each deal damage equal to their power to target "
                    "creature' parks whole. Retires on the bump that types the damage"
                ),
                census=_item_o_census("Combo Attack"),
                pins=("Combo Attack",),
                gap=_team_power_bite_parked,
                match=_team_power_bite_parked,
            ),
            Bridge(
                bridge_id="army_power_bite_dropped",
                key="damage_equal_power",
                subject="creature",
                kind="dropped_clause",
                todo=_upstream(
                    "Widespread Brutality's 'the Army you amassed deals damage equal "
                    "to its power to each non-Army creature' leaves no node beside "
                    "the amass. Retires on the bump that types the damage"
                ),
                census=_item_o_census("Widespread Brutality"),
                pins=("Widespread Brutality",),
                gap=_no_power_damage_node,
                match=_oracle_match(_ARMY_POWER_BITE_RX),
            ),
            Bridge(
                bridge_id="hellbent_damage_doubling_hollow",
                key="damage_doubling",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "Anthem of Rakdos's hellbent damage doubler stays a hollow "
                    "static. Retires on the bump that types the replacement"
                ),
                census=_item_o_census("Anthem of Rakdos"),
                pins=("Anthem of Rakdos",),
                gap=_hellbent_double_hollow,
                match=_hellbent_double_hollow,
            ),
            Bridge(
                bridge_id="team_double_strike_parked",
                key="team_boost_or_grant",
                subject="double strike",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "double strike handed to creatures of yours parks — Sylvia "
                    "Brightspear's 'Dragons your team controls', Aradesh's 'the "
                    "creature that attacked'. Retires on the bump that types the "
                    "grant"
                ),
                census=_item_o_census("Aradesh, the Founder", "Sylvia Brightspear"),
                pins=("Aradesh, the Founder", "Sylvia Brightspear"),
                gap=_double_strike_parked,
                match=_double_strike_parked,
            ),
            Bridge(
                bridge_id="chosen_creatures_double_strike_parked",
                key="team_boost_or_grant",
                subject="double strike",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "Sigarda's Vanguard's 'choose any number of creatures with "
                    "different powers' parks, so 'Those creatures gain double "
                    "strike' has no target. Retires on the bump that types the "
                    "choice"
                ),
                # Sigardian Zealot parks the same choice but grants vigilance:
                # out since 2026-11-25 (it read double strike before).
                census=(
                    "1 hit / the legal corpus (Sigarda's Vanguard), MTGJSON "
                    "2026-11-17 @ phase v0.131.0, 2026-11-25"
                ),
                pins=("Sigarda's Vanguard",),
                gap=_chosen_creatures_parked,
                match=_chosen_creatures_parked,
            ),
            Bridge(
                bridge_id="lone_attacker_double_strike_dropped",
                key="keyword_grant_target",
                subject="double strike",
                kind="dropped_clause",
                todo=_upstream(
                    "Jin Sakai, Ghost of Tsushima's intervening-if 'if no other "
                    "creatures are attacking that player' parks and its modes ('It "
                    "gains double strike', 'It can't be blocked') leave no node. "
                    "Retires on the bump that types the modes"
                ),
                census=_item_o_census("Jin Sakai, Ghost of Tsushima"),
                pins=("Jin Sakai, Ghost of Tsushima",),
                gap=_no_double_strike_grant,
                match=_oracle_match(_LONE_ATTACKER_DOUBLE_STRIKE_RX),
            ),
            Bridge(
                bridge_id="target_double_strike_parked",
                key="keyword_grant_target",
                subject="double strike",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "Urdnan, Dromoka Warrior's 'it gains double strike … instead' "
                    "behind a counter condition parks. Retires on the bump that "
                    "types the upgrade"
                ),
                census=_item_o_census("Urdnan, Dromoka Warrior"),
                pins=("Urdnan, Dromoka Warrior",),
                gap=_target_double_strike_parked,
                match=_target_double_strike_parked,
            ),
            Bridge(
                bridge_id="orphan_double_strike_grant",
                key="keyword_grant_target",
                subject="double strike",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "Violent Urge's delirium 'that creature gains double strike' "
                    "is its own unit with a back-reference and no target. Retires "
                    "on the bump that threads it to the spell's target"
                ),
                census=_item_o_census("Reyav, Master Smith", "Violent Urge"),
                pins=("Violent Urge",),
                gap=_orphan_double_strike_grant,
                match=_oracle_match(_THAT_CREATURE_DOUBLE_STRIKE_RX),
            ),
            Bridge(
                bridge_id="aftermath_face_double_strike",
                key="keyword_grant_target",
                subject="double strike",
                kind="missing_face",
                todo=(
                    "the W2c gap (ADR-0038): phase has no record for an aftermath "
                    "half (Onward // Victory's Victory, 'Target creature gains "
                    "double strike until end of turn'). Retires when the face gets "
                    "a unit"
                ),
                census=_item_o_census("Onward // Victory"),
                pins=("Onward // Victory",),
                gap=_text_only_face,
                match=_oracle_match(_TARGET_GAINS_DOUBLE_STRIKE_RX),
            ),
            Bridge(
                bridge_id="aftermath_face_bulk_draw",
                key="card_draw_engine",
                kind="missing_face",
                todo=(
                    "the W2c gap (ADR-0038): phase has no record for an aftermath "
                    "half whose instruction is a bulk draw (Spring // Mind's 'Draw "
                    "two cards'). Retires when the face gets a unit"
                ),
                census=(
                    "4 hits / the legal corpus (Spring // Mind, Farm // Market, "
                    "Leave // Chance, Mouth // Feed), MTGJSON @ phase v0.118.0, "
                    "2026-10-31"
                ),
                pins=(
                    "Spring // Mind",
                    "Farm // Market",
                    "Leave // Chance",
                    "Mouth // Feed",
                ),
                gap=_text_only_face,
                match=_oracle_match(_FACE_BULK_DRAW_RX),
            ),
            Bridge(
                bridge_id="aftermath_face_each_player_draw",
                key="card_draw_engine",
                kind="missing_face",
                todo=(
                    "the W2c gap (ADR-0038): phase has no record for Commit // "
                    "Memory's Memory ('Each player shuffles their hand and "
                    "graveyard into their library, then draws seven cards'). "
                    "Retires when the face gets a unit"
                ),
                census=(
                    "1 hit / the legal corpus (Commit // Memory), MTGJSON @ phase "
                    "v0.118.0, 2026-10-31"
                ),
                pins=("Commit // Memory",),
                gap=_text_only_face,
                match=_oracle_match(_FACE_EACH_PLAYER_DRAW_RX),
                scope="each",
            ),
            Bridge(
                bridge_id="role_attach_parked",
                key="voltron_makers",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "Become Brutes's 'create a Monster Role token attached to it' "
                    "parks as an unparsed_quantity residue. Retires on the bump "
                    "that types the Role"
                ),
                census=_item_o_census("Become Brutes", "Dunbarrow Revivalist"),
                pins=("Become Brutes",),
                gap=_role_attach_parked,
                match=_role_attach_parked,
            ),
            Bridge(
                bridge_id="aura_untap_back_reference_unbound",
                key="untap_engine",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "Howl of the Hunt's 'untap that creature' binds a "
                    "back-reference with no target in its unit, not the enchanted "
                    "creature. Retires on the bump that binds it"
                ),
                census=_item_o_census("Howl of the Hunt"),
                pins=("Howl of the Hunt",),
                gap=_orphan_untap_back_reference,
                match=_oracle_match(_AURA_UNTAP_THAT_RX),
            ),
            Bridge(
                bridge_id="landwalk_choice_grant_parked",
                key="keyword_grant_target",
                subject="landwalk",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "Barbarian Guides's 'gains snow landwalk of the chosen type' "
                    "parks. Retires on the bump that types the grant"
                ),
                census=_item_o_census("Barbarian Guides"),
                pins=("Barbarian Guides",),
                gap=_landwalk_grant_parked,
                match=_landwalk_grant_parked,
            ),
            Bridge(
                bridge_id="keyword_swap_parked",
                key="keyword_grant_target",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "Phyrexian Splicer's keyword choice and its 'another target "
                    "creature gains it' park. Retires on the bump that types the "
                    "swap"
                ),
                census=_item_o_census("Phyrexian Splicer"),
                pins=("Phyrexian Splicer",),
                gap=_splice_grant_parked,
                match=_splice_grant_parked,
            ),
            Bridge(
                bridge_id="quoted_grant_read_as_token_replacement",
                key="keyword_grant_target",
                subject="ability",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "Sokrates, Athenian Teacher's quoted damage-prevention grant to "
                    "a target creature reads as a token-creation replacement with no "
                    "target. Retires on the bump that types the grant"
                ),
                census=_item_o_census("Sokrates, Athenian Teacher"),
                pins=("Sokrates, Athenian Teacher",),
                gap=_quoted_grant_read_as_token_replacement,
                match=_oracle_match(_QUOTED_PREVENT_GRANT_RX),
            ),
        )
    }
)


# ── Tribe references phase drops (backlog (o), the tribe pages' last pass) ─────
# The tribe pages page by ``subtype_ref`` (the subtypes a card's filters name,
# ``crosswalk.subtype_refs``) and ``chosen_type_matters`` (a chosen creature
# type's payoffs, ``crosswalk.chosen_type_payoffs``) with no oracle pattern
# beside them, so a tribe reference phase parks or drops reaches the page only
# through a row here. A dropped clause's gap is the read itself coming up empty
# for the row's tribe; a parked clause's gap is its words still parked (the row's
# match too), so either way a bump that types the clause retires the row. A type
# the card grants pages the tribe's main page only (scope ``any``): a grant is
# the enabler, not a payoff.
_GOBLINS_DEVOURED_RX = re.compile(r"\bnumber of Goblins it devoured\b", re.IGNORECASE)
_ELF_CARD_TO_HAND_RX = re.compile(
    r"\bup to one Elf card from among them into your hand\b", re.IGNORECASE
)
_ZOMBIE_GRANT_PARKED_RX = re.compile(
    r"\bthey're (?:black )?Zombies in addition to their other\b", re.IGNORECASE
)
_ZOMBIE_REFERENCE_PARKED_RX = re.compile(r"\bZombies you control gain\b", re.IGNORECASE)
_ZOMBIE_GRANT_DROPPED_RX = re.compile(r"\band is a black Zombie\b", re.IGNORECASE)
_BLOCKED_BY_ZOMBIE_RX = re.compile(
    r"\bthat blocked or was blocked by a Zombie\b", re.IGNORECASE
)
_PERPETUAL_DRAGON_GRANT_RX = re.compile(
    r"\bperpetually becomes a Dragon\b", re.IGNORECASE
)
_PERPETUAL_DRAGON_RX = re.compile(
    r"\bDragon cards in your hand perpetually\b", re.IGNORECASE
)
_SHARES_A_TYPE_WITH_IT_RX = re.compile(
    r"\bcreature you control that shares a creature type with it\b", re.IGNORECASE
)
_SHARES_A_TYPE_WITH_TAPPED_RX = re.compile(
    r"\bshares a creature type with each creature tapped this way\b", re.IGNORECASE
)
_WIZARD_COUNT_RX = re.compile(r"\bthe number of Wizards you control\b", re.IGNORECASE)
_WIZARD_ENTERING_RX = re.compile(
    r"\bIf a Wizard you control entering causes\b", re.IGNORECASE
)
_MOST_WIZARDS_RX = re.compile(r"\bcontrols the most Wizards\b", re.IGNORECASE)
_IS_A_HUMAN_RX = re.compile(r"\bit's a Human\b", re.IGNORECASE)
_HUMAN_ENTERS_COUNTER_RX = re.compile(
    r"\beach Human creature you control enters with\b", re.IGNORECASE
)
_HUMAN_TOKEN_MODE_RX = re.compile(r"^\d+/\d+ Human \w+ with\b", re.IGNORECASE)
_CHOSEN_TYPE_MAJORITY_RX = re.compile(
    r"\bIf you control more creatures of that type than each other player\b",
    re.IGNORECASE,
)


def _names_yours(tree: ConceptTree, subtype: str) -> bool:
    return subtype in subtype_refs(tree).yours


def _names_any(tree: ConceptTree, subtype: str) -> bool:
    return subtype in subtype_refs(tree).any_side


def _goblins_devoured_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _GOBLINS_DEVOURED_RX)


def _no_elf_reference(tree: ConceptTree) -> bool:
    return not _names_yours(tree, "Elf")


def _zombie_grant_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _ZOMBIE_GRANT_PARKED_RX)


def _zombie_reference_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _ZOMBIE_REFERENCE_PARKED_RX)


def _no_zombie_reference_any_side(tree: ConceptTree) -> bool:
    return not _names_any(tree, "Zombie")


def _perpetual_dragon_grant_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _PERPETUAL_DRAGON_GRANT_RX)


def _perpetual_dragon_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _PERPETUAL_DRAGON_RX)


def _shares_a_type_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _SHARES_A_TYPE_WITH_IT_RX)


def _no_shares_a_type_filter(tree: ConceptTree) -> bool:
    return not subtype_refs(tree).shares_type


def _wizard_count_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _WIZARD_COUNT_RX)


def _no_wizard_reference(tree: ConceptTree) -> bool:
    return not _names_yours(tree, "Wizard")


def _most_wizards_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _MOST_WIZARDS_RX)


def _is_a_human_unrecognized(tree: ConceptTree) -> bool:
    return _unrecognized_says(tree, _IS_A_HUMAN_RX)


def _no_human_reference(tree: ConceptTree) -> bool:
    return not _names_yours(tree, "Human")


def _human_token_mode_parked(tree: ConceptTree) -> bool:
    return _parked_says(tree, _HUMAN_TOKEN_MODE_RX)


def _no_chosen_type_payoff(tree: ConceptTree) -> bool:
    return not chosen_type_payoffs(tree).sites


def _reference_row(
    bridge_id: str,
    subject: str,
    kind: str,
    what: str,
    pins: tuple[str, ...],
    gap: Callable[[ConceptTree], bool],
    match: Callable[[ConceptTree], bool] | None = None,
    *,
    key: str = "subtype_ref",
    scope: str = "you",
) -> Bridge:
    """One tribe-reference row: ``what`` phase parks, drops or misreads, on
    ``pins`` (the whole legal corpus's hits). With no ``match`` the gap is the
    match too (a clause no oracle pattern finds whole)."""
    return Bridge(
        bridge_id=bridge_id,
        key=key,
        scope=scope,
        subject=subject,
        kind=kind,
        todo=_upstream(
            f"{what}: no IR read names the reference. Retires on the bump that types it"
        ),
        census=_item_o_census(*pins),
        pins=pins,
        gap=gap,
        match=match or gap,
    )


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            # A Goblin sacrifice outlet (CR 702.82a devour) whose payoff counts
            # the Goblins it devoured.
            _reference_row(
                "goblins_devoured_parked",
                "Goblin",
                "upstream_parse_failure",
                "Voracious Dragon's 'twice the number of Goblins it devoured'",
                ("Voracious Dragon",),
                _goblins_devoured_parked,
                _oracle_match(_GOBLINS_DEVOURED_RX),
            ),
            _reference_row(
                "elf_card_to_hand_dropped",
                "Elf",
                "dropped_clause",
                "Bounty of Skemfar's 'up to one Elf card from among them into "
                "your hand' beside its land dig",
                ("Bounty of Skemfar",),
                _no_elf_reference,
                _oracle_match(_ELF_CARD_TO_HAND_RX),
            ),
            # A reanimation that makes its creatures Zombies (a grant), and a
            # grant to the Zombies you control.
            _reference_row(
                "zombie_grant_parked",
                "Zombie",
                "upstream_parse_failure",
                "'They're (black) Zombies in addition to their other types' after "
                "a mass reanimation",
                (
                    "Afterlife from the Loam",
                    "Ghouls' Night Out",
                    "Grimoire of the Dead",
                ),
                _zombie_grant_parked,
                _oracle_match(_ZOMBIE_GRANT_PARKED_RX),
                scope="any",
            ),
            _reference_row(
                "zombie_reference_parked",
                "Zombie",
                "upstream_parse_failure",
                "Wand of Orcus's 'it and Zombies you control gain deathtouch'",
                ("Wand of Orcus",),
                _zombie_reference_parked,
                _oracle_match(_ZOMBIE_REFERENCE_PARKED_RX),
            ),
            _reference_row(
                "zombie_grant_dropped",
                "Zombie",
                "dropped_clause",
                "Nim Deathmantle's 'and is a black Zombie'",
                ("Nim Deathmantle",),
                _no_zombie_reference_any_side,
                _oracle_match(_ZOMBIE_GRANT_DROPPED_RX),
                scope="any",
            ),
            _reference_row(
                "blocked_by_zombie_dropped",
                "Zombie",
                # dropped whole through v0.118.0; phase v0.131.0 parks the whole
                # spell as a ``block_history_partner`` residue (the exile itself
                # recovered, the Zombie reference not)
                "upstream_parse_failure",
                "Time to Reflect's 'that blocked or was blocked by a Zombie this turn'",
                ("Time to Reflect",),
                _no_zombie_reference_any_side,
                _oracle_match(_BLOCKED_BY_ZOMBIE_RX),
                scope="any",
            ),
            _reference_row(
                "perpetual_dragon_grant_parked",
                "Dragon",
                "upstream_parse_failure",
                "Heir to Dragonfire's Alchemy 'perpetually becomes a Dragon'",
                ("Heir to Dragonfire",),
                _perpetual_dragon_grant_parked,
                _oracle_match(_PERPETUAL_DRAGON_GRANT_RX),
                scope="any",
            ),
            _reference_row(
                "perpetual_dragon_parked",
                "Dragon",
                "upstream_parse_failure",
                "Sarkhan, Wanderer to Shiv's Alchemy 'Dragon cards in your hand "
                "perpetually gain'",
                ("Sarkhan, Wanderer to Shiv",),
                _perpetual_dragon_parked,
                _oracle_match(_PERPETUAL_DRAGON_RX),
            ),
            # "Shares a creature type" payoffs for any tribe (Coat of Arms' kin).
            _reference_row(
                "shares_a_type_parked",
                "shared",
                "upstream_parse_failure",
                "Holy Frazzle-Cannon's 'each other creature you control that shares "
                "a creature type with it'",
                ("Invasion of New Capenna // Holy Frazzle-Cannon",),
                _shares_a_type_parked,
                _oracle_match(_SHARES_A_TYPE_WITH_IT_RX),
            ),
            _reference_row(
                "shares_a_type_dropped",
                "shared",
                "dropped_clause",
                "Cryptic Gateway's 'a creature card from your hand that shares a "
                "creature type with each creature tapped this way'",
                ("Cryptic Gateway",),
                _no_shares_a_type_filter,
                _oracle_match(_SHARES_A_TYPE_WITH_TAPPED_RX),
            ),
            _reference_row(
                "wizard_count_parked",
                "Wizard",
                "upstream_parse_failure",
                "Kaza, Roil Chaser's 'where X is the number of Wizards you control'",
                ("Kaza, Roil Chaser",),
                _wizard_count_parked,
                _oracle_match(_WIZARD_COUNT_RX),
            ),
            _reference_row(
                "wizard_entering_dropped",
                "Wizard",
                "dropped_clause",
                "Naban, Dean of Iteration's 'If a Wizard you control entering' (the "
                "trigger doubler's cause keeps no filter)",
                ("Naban, Dean of Iteration",),
                _no_wizard_reference,
                _oracle_match(_WIZARD_ENTERING_RX),
            ),
            _reference_row(
                "most_wizards_parked",
                "Wizard",
                "upstream_parse_failure",
                "Thoughtbound Primoc's 'the player who controls the most Wizards "
                "gains control of'",
                ("Thoughtbound Primoc",),
                _most_wizards_parked,
                _oracle_match(_MOST_WIZARDS_RX),
                scope="any",
            ),
            _reference_row(
                "is_a_human_unrecognized",
                "Human",
                "upstream_parse_failure",
                "Bonds of Faith's 'as long as it's a Human' condition",
                ("Bonds of Faith",),
                _is_a_human_unrecognized,
                _oracle_match(_IS_A_HUMAN_RX),
            ),
            _reference_row(
                "human_enters_counter_misparse",
                "Human",
                "upstream_parse_failure",
                "Dearly Departed's 'each Human creature you control enters with an "
                "additional +1/+1 counter' (read as a replacement on the card "
                "itself through v0.104.0, an as_long_as_gate residue since "
                "v0.118.0)",
                ("Dearly Departed",),
                _no_human_reference,
                _oracle_match(_HUMAN_ENTERS_COUNTER_RX),
            ),
            _reference_row(
                "human_token_modes_parked",
                "Human",
                "upstream_parse_failure",
                "Outlaws' Merriment's random Human token modes",
                ("Outlaws' Merriment",),
                _human_token_mode_parked,
                key="token_maker",
            ),
            # A chosen creature type's payoffs (any tribe).
            _reference_row(
                "chosen_type_majority_dropped",
                "",
                "dropped_clause",
                "Peer Pressure's 'If you control more creatures of that type than "
                "each other player' (the steal keeps no condition)",
                ("Peer Pressure",),
                _no_chosen_type_payoff,
                _oracle_match(_CHOSEN_TYPE_MAJORITY_RX),
                key="chosen_type_matters",
            ),
        )
    }
)


# ── keyword_bodies: one card's dropped keyword (backlog (o), the keyword tribe) ──
# The keyword a card puts on a body of yours where phase keeps no node that
# carries it and the correction layer has no general shape to read
# (``_card_ir.dropped_keywords`` and the recovery stage's ``body_keywords`` read
# the shapes). Each row gates on ``keyword_bodies`` still lacking the keyword, so
# a phase bump that types it retires the row. The rows serve what the keyword
# tribe's oracle pattern paged before backlog (o)'s fourth pass dropped it — the
# prior serving they restore is that page's, not an ident the card had.
def _no_flying_body(tree: ConceptTree) -> bool:
    return "flying" not in keyword_bodies(tree)


def _no_trample_body(tree: ConceptTree) -> bool:
    return "trample" not in keyword_bodies(tree)


def _no_menace_body(tree: ConceptTree) -> bool:
    return "menace" not in keyword_bodies(tree)


def _no_deathtouch_body(tree: ConceptTree) -> bool:
    return "deathtouch" not in keyword_bodies(tree)


def _no_haste_body(tree: ConceptTree) -> bool:
    return "haste" not in keyword_bodies(tree)


def _no_vigilance_body(tree: ConceptTree) -> bool:
    return "vigilance" not in keyword_bodies(tree)


def _no_first_strike_body(tree: ConceptTree) -> bool:
    return "first strike" not in keyword_bodies(tree)


def _no_shadow_body(tree: ConceptTree) -> bool:
    return "shadow" not in keyword_bodies(tree)


def _no_indestructible_body(tree: ConceptTree) -> bool:
    return "indestructible" not in keyword_bodies(tree)


def _no_ward_body(tree: ConceptTree) -> bool:
    return "ward" not in keyword_bodies(tree)


def _no_flash_body(tree: ConceptTree) -> bool:
    return "flash" not in keyword_bodies(tree)


def _no_defender_body(tree: ConceptTree) -> bool:
    """A body with defender the card is or makes (``made_keyword_bodies``: the
    lane reads defender there, a grant of it being a drawback)."""
    return "defender" not in keyword_bodies(
        tree
    ) or "defender" not in made_keyword_bodies(tree)


_NO_KEYWORD_BODY: dict[str, Callable[[ConceptTree], bool]] = {
    "flying": _no_flying_body,
    "trample": _no_trample_body,
    "menace": _no_menace_body,
    "deathtouch": _no_deathtouch_body,
    "haste": _no_haste_body,
    "vigilance": _no_vigilance_body,
    "first strike": _no_first_strike_body,
    "shadow": _no_shadow_body,
    "indestructible": _no_indestructible_body,
    "ward": _no_ward_body,
    "flash": _no_flash_body,
    "defender": _no_defender_body,
}


def _keyword_body_row(
    bridge_id: str,
    subject: str,
    kind: str,
    what: str,
    pins: tuple[str, ...],
    match: Callable[[ConceptTree], bool],
) -> Bridge:
    """One dropped-keyword row: ``what`` phase drops on ``pins`` (the whole legal
    corpus's hits), served as ``keyword_bodies|you|<subject>``."""
    return Bridge(
        bridge_id=bridge_id,
        key="keyword_bodies",
        subject=subject,
        kind=kind,
        todo=_upstream(f"{what}. Retires on the bump that types the {subject}"),
        census=(
            f"{len(pins)} hit{'s' if len(pins) != 1 else ''} / the legal corpus "
            f"({', '.join(pins)}), MTGJSON 2026-10-17 @ phase v0.104.0, 2026-10-26"
        ),
        pins=pins,
        gap=_NO_KEYWORD_BODY[subject],
        match=match,
    )


def _monster_role_parked(tree: ConceptTree) -> bool:
    """Whether a residue parks "create a Monster Role token" (Become Brutes): a
    typed Monster Role ``Token`` carries its own "Enchanted creature gets +1/+1 and
    has trample" (``_card_ir.dropped_keywords``, CR 111.10k), a parked one none."""
    return "Monster Role" in (tree.oracle or "") and any(
        "Monster Role token" in t for t in tree.residues()
    )


_CAST_THIS_WAY_HASTE_RX = re.compile(
    r"\bIf you cast a creature spell this way, it gains haste\b"
)


_SUSPEND_GRANT_RX = re.compile(r"\bIf it doesn't have suspend, it gains suspend\b")


def _suspend_grant_parked(tree: ConceptTree) -> bool:
    """Whether a residue parks "If it doesn't have suspend, it gains suspend" (a
    typed grant is ``crosswalk.suspends_own_card``'s)."""
    return _parked_says(tree, _SUSPEND_GRANT_RX)


def _cast_this_way_haste_parked(tree: ConceptTree) -> bool:
    return _oracle_says(tree, _CAST_THIS_WAY_HASTE_RX) and _parked_says(
        tree, _CAST_THIS_WAY_HASTE_RX
    )


def _cast_this_way_haste_dropped(tree: ConceptTree) -> bool:
    return _oracle_says(tree, _CAST_THIS_WAY_HASTE_RX) and not _parked_says(
        tree, _CAST_THIS_WAY_HASTE_RX
    )


def _keyword_tribe_subjects(tree: ConceptTree) -> frozenset[str]:
    """The keywords the ``keyword_tribe`` lane reads a payoff of: the structural
    ``WithKeyword`` filters and the synthesis stage's keyword-tribe nodes."""
    from mtg_utils._analysis.tree_synthesis.types_tribal import (
        structural_keyword_subjects,
    )

    return structural_keyword_subjects(tree) | {
        s
        for c in tree.iter_concepts()
        if c.concept == "synth_keyword_tribe"
        for s in c.subject
    }


def _no_defender_payoff(tree: ConceptTree) -> bool:
    return "Defender" not in _keyword_tribe_subjects(tree)


def _keyword_payoff_row(
    bridge_id: str,
    subject: str,
    what: str,
    pin: str,
    rx: str,
    gap: Callable[[ConceptTree], bool],
    kind: str = "dropped_clause",
) -> Bridge:
    """One keyword-tribe payoff phase types with no keyword filter: ``what`` on
    ``pin`` (the legal corpus's one hit), served as ``keyword_tribe|you|<subject>``."""
    return Bridge(
        bridge_id=bridge_id,
        key="keyword_tribe",
        subject=subject,
        kind=kind,
        todo=_upstream(f"{what}. Retires on the bump that types the condition"),
        census=f"1 hit / the legal corpus ({pin}), MTGJSON 2026-10-17 @ phase "
        "v0.104.0, 2026-10-26",
        pins=(pin,),
        gap=gap,
        match=_oracle_match(re.compile(rx)),
    )


_KEYWORD_BODY_ROWS: tuple[tuple[str, str, str, str, tuple[str, ...], str], ...] = (
    (
        "furygale_flocking_token_flying",
        "flying",
        "dropped_clause",
        (
            "Furygale Flocking's 'create two 3/3 blue and red Elemental creature "
            "tokens "
            "with flying', a swallowed clause"
        ),
        ("Furygale Flocking",),
        r"\bElemental creature tokens with flying that attack\b",
    ),
    (
        "welcome_the_darkness_token_flying",
        "flying",
        "upstream_parse_failure",
        (
            "Welcome the Darkness's 'Create an X/X black Demon creature token with "
            "flying', parked in a CantGainLife static's description"
        ),
        ("Welcome the Darkness",),
        r"\bCreate an X/X black Demon creature token with flying\b",
    ),
    (
        "skeleton_token_suspected_dropped",
        "menace",
        "dropped_clause",
        (
            "Case of the Stashed Skeleton's 'create a 2/1 black Skeleton creature "
            "token "
            "and suspect it' (CR 701.60c: a suspected creature has menace)"
        ),
        ("Case of the Stashed Skeleton",),
        r"\bSkeleton creature token and suspect it\b",
    ),
    (
        "devil_tokens_gain_haste_dropped",
        "haste",
        "dropped_clause",
        (
            "Burn Down the House's 'They gain haste until end of turn' after its Devil "
            "tokens"
        ),
        ("Burn Down the House",),
        r"\bDevil creature tokens\b[^.]*\.\"?\s*They gain haste\b",
    ),
    (
        "stolen_creature_gains_haste_dropped",
        "haste",
        "dropped_clause",
        (
            "Yasova Dragonclaw's 'untap that creature, and it gains haste until end of "
            "turn' after its gain control"
        ),
        ("Yasova Dragonclaw",),
        r"\buntap that creature, and it gains haste\b",
    ),
    (
        "encore_grant_parked",
        "haste",
        "upstream_parse_failure",
        (
            "Araumi of the Dead Tide's 'Target creature card in your graveyard gains "
            "encore' (CR 702.141a: the encore tokens gain haste), an Unimplemented "
            "residue"
        ),
        ("Araumi of the Dead Tide",),
        r"\bgains? encore\b",
    ),
    (
        "energy_unearth_parked",
        "haste",
        "upstream_parse_failure",
        (
            "Salvation Colossus's 'Unearth—Pay eight {E}' (CR 702.84a: the returned "
            "card gains haste), an Unimplemented residue"
        ),
        ("Salvation Colossus",),
        r"\bUnearth—Pay\b",
    ),
    (
        "self_suspend_haste_dropped",
        "haste",
        "grammar_straggler",
        (
            "Sinister Concierge's 'you may exile it and put three time counters on it. "
            "… Each card exiled this way that doesn't have suspend gains suspend' (CR "
            "702.62a: a creature spell cast this way gains haste), typed onto the "
            "exiled cards, whose owner no read tells"
        ),
        ("Sinister Concierge",),
        r"\byou may exile it and put three time counters on it\b",
    ),
    (
        "graveyard_card_suspended_owner_dropped",
        "haste",
        "dropped_clause",
        (
            "Soovril, Patient Antiquarian's 'target nonland card in exile that was "
            "put there from your graveyard this turn' (typed with no owner, so "
            "``crosswalk.suspends_own_card`` can't tell it's yours) that 'gains "
            "suspend' (CR 702.62a: a creature spell cast this way gains haste)"
        ),
        ("Soovril, Patient Antiquarian",),
        r"\bput there from your graveyard this turn\. If it doesn't have suspend\b",
    ),
    (
        "each_other_player_dragon_flying",
        "flying",
        "grammar_straggler",
        (
            "Death by Dragons's 'Each player other than target player creates a 5/5 "
            "red Dragon creature token with flying' (you, unless you target "
            "yourself), read as another player's token"
        ),
        ("Death by Dragons",),
        r"\bEach player other than target player creates a 5/5 red Dragon\b",
    ),
    (
        "ice_counter_defender_swallowed",
        "defender",
        "upstream_parse_failure",
        (
            "Woolly Razorback's 'As long as this creature has an ice counter on it, "
            "prevent all combat damage it would deal and it has defender' (an "
            "as_long_as_gate residue since phase v0.118.0; the grant swallowed "
            "before)"
        ),
        ("Woolly Razorback",),
        r"\bprevent all combat damage it would deal and it has defender\b",
    ),
    (
        "untapped_artifacts_indestructible_swallowed",
        "indestructible",
        "upstream_parse_failure",
        (
            "Guardian Beast's 'As long as this creature is untapped, noncreature "
            "artifacts you control can't be enchanted, they have indestructible', "
            "typed as a CantBeEnchanted static on itself"
        ),
        ("Guardian Beast",),
        r"\bcan't be enchanted, they have indestructible\b",
    ),
    (
        "put_attacking_gains_indestructible_swallowed",
        "indestructible",
        "dropped_clause",
        (
            "Nick Fury, Spymaster's 'It enters tapped and attacking and gains "
            "indestructible until end of turn', a swallowed clause"
        ),
        ("Nick Fury, Spymaster",),
        r"\bIt enters tapped and attacking and gains indestructible\b",
    ),
    (
        "dig_onto_battlefield_indestructible_counter_dropped",
        "indestructible",
        "dropped_clause",
        (
            "Wakanda Forever!'s 'You may put a permanent card from among them onto "
            "the battlefield with an indestructible counter on it' (typed as a Dig "
            "to the hand alone)"
        ),
        ("Wakanda Forever!",),
        r"\bonto the battlefield with an indestructible counter on it\b",
    ),
    (
        "cloak_parked",
        "ward",
        "upstream_parse_failure",
        (
            "Become Anonymous's 'shuffle that pile, then cloak those cards' (CR "
            "701.58a: a cloaked card is a 2/2 creature with ward {2}), an "
            "Unimplemented residue"
        ),
        ("Become Anonymous",),
        r"\bthen cloak those cards\b",
    ),
    (
        "cloak_dropped",
        "ward",
        "dropped_clause",
        (
            "Hide in Plain Sight's 'cloak two of them' (CR 701.58a: a cloaked card "
            "is a 2/2 creature with ward {2}), typed as a Dig with no destination"
        ),
        ("Hide in Plain Sight",),
        r"\bcloak two of them\b",
    ),
)

# Phyrexian Splicer moves a chosen keyword to another creature (CR 113.10): one
# row per keyword it can hand a body of yours that a page names.
_KEYWORD_BODY_ROWS += tuple(
    (
        f"chosen_keyword_moved_{kw.replace(' ', '_')}",
        kw,
        "upstream_parse_failure",
        (
            "Phyrexian Splicer's 'Choose flying, first strike, trample, or shadow: … "
            "another target creature gains it', the choice parked as a cost residue"
        ),
        ("Phyrexian Splicer",),
        r"\bChoose flying, first strike, trample, or shadow\b",
    )
    for kw in ("flying", "first strike", "trample", "shadow")
)

BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            _keyword_body_row(
                "monster_role_trample_parked",
                "trample",
                "upstream_parse_failure",
                "Become Brutes's 'For each of those creatures, create a Monster Role "
                "token attached to it', an Unimplemented residue (the Role's "
                "'has trample' with it)",
                ("Become Brutes",),
                _monster_role_parked,
            ),
            *(
                _keyword_body_row(
                    bid, subject, kind, what, pins, _oracle_match(re.compile(rx))
                )
                for bid, subject, kind, what, pins, rx in _KEYWORD_BODY_ROWS
            ),
            _keyword_body_row(
                "cast_this_way_gains_haste_dropped",
                "haste",
                "dropped_clause",
                "Thundermane Dragon's 'If you cast a creature spell this way, it "
                "gains haste until end of turn' after its cast from the library top",
                ("Thundermane Dragon",),
                _cast_this_way_haste_dropped,
            ),
            _keyword_body_row(
                "cast_this_way_gains_haste_parked",
                "haste",
                "upstream_parse_failure",
                "Alaundo the Seer's granted 'If you cast a creature spell this way, "
                "it gains haste until end of turn', an Unimplemented residue",
                ("Alaundo the Seer",),
                _cast_this_way_haste_parked,
            ),
            _keyword_body_row(
                "own_card_suspend_grant_parked",
                "haste",
                "upstream_parse_failure",
                "The Eleventh Doctor's 'exile a card from your hand … If it doesn't "
                "have suspend, it gains suspend' (CR 702.62a: a creature spell cast "
                "this way gains haste), the grant an Unimplemented residue",
                ("The Eleventh Doctor",),
                _suspend_grant_parked,
            ),
            # Solid Footing's and Ram Through's rows retired 2026-11-27: phase
            # types both payoffs at every tag from v0.66.0, read by
            # ``types_tribal.structural_keyword_subjects``.
            _keyword_payoff_row(
                "equipped_defender_attack_misread",
                "Defender",
                "Warmonger's Chariot's 'As long as equipped creature has defender, it "
                "can attack as though it didn't have defender' (typed onto the "
                "Equipment itself, a SelfRef)",
                "Warmonger's Chariot",
                r"\bAs long as equipped creature has defender, it can attack\b",
                _no_defender_payoff,
                kind="upstream_parse_failure",
            ),
        )
    }
)


# Sower of Discord's "As this creature enters, choose two players. Whenever damage
# is dealt to one of the chosen players, the other chosen player also loses that
# much life." Phase parks the choice and types the trigger's event as an
# ``Unknown`` mode, so the LoseLife names no player and the lifeloss lane reads it
# as yours. Its rulings: the two players are different, you can be one of them,
# and the second player's loss isn't damage, only a life-total change (CR 119.3).
# Chosen as two opponents, it drains them.
_CHOSEN_PLAYER_DAMAGE_RX = re.compile(
    r"\bwhenever damage is dealt to one of the chosen players\b", re.IGNORECASE
)


def _chosen_player_trigger_parked(tree: ConceptTree) -> bool:
    return _says(_CHOSEN_PLAYER_DAMAGE_RX, tree.unknown_trigger_modes())


# Helm of Obedience's "Target opponent mills a card, then repeats this process until
# a creature card or X cards have been put into their graveyard this way … put one
# of them onto the battlefield under your control" parks the repeated mill as an
# ``unparsed_verb_arguments`` residue, so the ChangeZone after it names a parent
# target nothing chose and the theft lane sees no card of theirs: a permanent's
# controller is the player under whose control it entered (CR 110.2).
_MILL_UNTIL_CREATURE_RX = re.compile(
    r"\bmills? a card, then repeats this process until a creature card\b",
    re.IGNORECASE,
)


def _mill_until_creature_parked(tree: ConceptTree) -> bool:
    return _says(
        _MILL_UNTIL_CREATURE_RX, tree.residues("unparsed_verb_arguments")
    ) and any(
        getattr(c.node, "enters_under", None) == "You"
        for c in tree.effect_concepts("change_zone")
    )


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="chosen_players_drain_trigger_parked",
                key="lifeloss_makers",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "Sower of Discord's 'choose two players' parks and its 'Whenever "
                    "damage is dealt to one of the chosen players' trigger is an "
                    "Unknown mode. Retires on the bump that types the chosen players"
                ),
                census=(
                    "1 hit / the legal corpus (Sower of Discord), MTGJSON 2026-10-17 "
                    "@ phase v0.118.0, 2026-10-30"
                ),
                pins=("Sower of Discord",),
                gap=_chosen_player_trigger_parked,
                match=_oracle_match(_CHOSEN_PLAYER_DAMAGE_RX),
                scope="opponents",
            ),
            Bridge(
                bridge_id="mill_until_creature_steal_parked",
                key="gain_control",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "Helm of Obedience's 'mills a card, then repeats this process "
                    "until a creature card …' parks as an unparsed_verb_arguments "
                    "residue, leaving the steal's ChangeZone with an unbound "
                    "ParentTarget. Retires on the bump that types the repeated mill"
                ),
                census=(
                    "1 hit / the legal corpus (Helm of Obedience), MTGJSON "
                    "2026-10-17 @ phase v0.118.0, 2026-10-30"
                ),
                pins=("Helm of Obedience",),
                gap=_mill_until_creature_parked,
                match=_oracle_match(_MILL_UNTIL_CREATURE_RX),
            ),
        )
    }
)


# Guardian of the Ages' "When a creature attacks you or a planeswalker you control,
# if this creature has defender, it loses defender and gains trample" parks the
# whole body as an ``unparsed_condition`` residue, so no ``RemoveKeyword`` says it
# stops being a defender. Its rulings: the loss lasts indefinitely, so it attacks
# from then on, and the membership floor's commander-damage carrier fallback
# (CR 903.10a: combat damage) keeps it, as it keeps Torpid Moloch's typed
# "loses defender".
_LOSES_DEFENDER_RX = re.compile(r"\bit loses defender\b", re.IGNORECASE)


def _loses_defender_parked(tree: ConceptTree) -> bool:
    return _says(_LOSES_DEFENDER_RX, tree.residues("unparsed_condition"))


def _no_typed_defender_loss(tree: ConceptTree) -> bool:
    """No ``RemoveKeyword`` anywhere: the typed loss the lane reads (Torpid
    Moloch's) is absent."""
    return not tree.has_typed("RemoveKeyword")


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="loses_defender_trigger_parked",
                key="voltron_matters",
                kind="upstream_parse_failure",
                todo=_residue_todo(
                    "Guardian of the Ages' attack trigger 'if this creature has "
                    "defender, it loses defender and gains trample'",
                    "unparsed_condition",
                ),
                census=(
                    "1 hit / the legal corpus (Guardian of the Ages), MTGJSON "
                    "2026-10-17 @ phase v0.118.0, 2026-11-01"
                ),
                pins=("Guardian of the Ages",),
                gap=_no_typed_defender_loss,
                match=_loses_defender_parked,
                subject="carrier",
            ),
        )
    }
)


# Mirrormind Crown's "As long as this Equipment is attached to a creature, the
# first time you would create one or more tokens each turn, you may instead
# create that many tokens that are copies of equipped creature" parks as an
# ``as_long_as_gate`` residue, so no ``CreateToken`` replacement says it pays off
# the tokens you make (CR 614.1a: "instead"), as Anointed Procession's does.
_PARKED_TOKEN_REPLACEMENT_RX = re.compile(
    r"\byou would create one or more tokens\b", re.IGNORECASE
)


def _token_replacement_parked(tree: ConceptTree) -> bool:
    return _says(_PARKED_TOKEN_REPLACEMENT_RX, tree.residues("as_long_as_gate"))


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="token_creation_replacement_parked",
                key="tokens_matter",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "Mirrormind Crown's 'the first time you would create one or "
                    "more tokens each turn, you may instead create that many tokens "
                    "that are copies of equipped creature', an Unimplemented "
                    "as_long_as_gate residue. Retires on the bump that types the "
                    "CreateToken replacement"
                ),
                census=(
                    "1 hit / the legal corpus (Mirrormind Crown), phase v0.118.0 "
                    "card-data, 2026-11-01"
                ),
                pins=("Mirrormind Crown",),
                gap=_token_replacement_parked,
                match=_token_replacement_parked,
            ),
        )
    }
)


# ── Izzet Generatorium → energy_makers ───────────────────────────────────────
# "If you would get one or more {E}, you get that many plus one {E} instead."
# Phase v0.118.0 parks the whole line as a ``replacement_structure`` residue
# ("Replacement pattern matched but line failed replacement parser"), so no
# energy gain reaches the energy_makers read and the card is an energy payoff
# only. A replacement that adds to the resource (CR 614.1a: "instead" marks a
# replacement effect) is the strongest maker of it; Living Energy's guides add
# it first, and the tuner's needs read ranked it behind Aether Swooper
# (2026-11-01).
_ENERGY_PLUS_ONE_RX = re.compile(
    r"\byou get that many plus one \{E\} instead\b", re.IGNORECASE
)


def _energy_plus_one_parked(tree: ConceptTree) -> bool:
    return _says(_ENERGY_PLUS_ONE_RX, tree.residues("replacement_structure"))


# ── Phase v0.131.0's fail-closed lines the recovery stage can't read ──────────
# Revivify's d20 row "15+ | Return those cards from your graveyard to the
# battlefield": "those cards" are the creature cards the 1—14 row names, a row
# (an ability) of its own, so the recovered reanimation names no card type
# (permanent_recast's reanimate and creature_recursion's battlefield).
_THOSE_CARDS_REANIMATED_RX = re.compile(
    r"\breturn those cards from your graveyard to the battlefield\b", re.IGNORECASE
)
# The antecedent the row before names: "Return all creature cards in your
# graveyard that were put there from the battlefield this turn to your hand".
_CREATURE_CARDS_ANTECEDENT_RX = re.compile(
    r"\breturn all creature cards in your graveyard\b", re.IGNORECASE
)


def _those_cards_reanimation_parked(tree: ConceptTree) -> bool:
    return _says(
        _THOSE_CARDS_REANIMATED_RX, tree.residues("unrecognized_clause_head")
    ) and _oracle_says(tree, _CREATURE_CARDS_ANTECEDENT_RX)


# "Creatures you control can't be the targets of blue or black spells" (Autumn's
# Veil) / "Permanents you control can't be the targets of blue or black spells
# your opponents control" (Display of Dominance): a targeting restriction over
# your board, no verb or keyword for the grammar to read (phase v0.118.0 typed
# it as a Shroud / Hexproof grant, which it isn't: only spells of two colours).
_YOURS_UNTARGETABLE_RX = re.compile(
    r"\b(?:creatures|permanents) you control can't be the targets of\b",
    re.IGNORECASE,
)


def _yours_untargetable_parked(tree: ConceptTree) -> bool:
    return _says(_YOURS_UNTARGETABLE_RX, tree.residues("unrecognized_clause_head"))


# Thrasta, Tempest's Roar's "This spell costs {3} less to cast for each other
# spell cast this turn" (CR 601.2f: a cost reduction), parked whole as a
# ``static_structure`` residue: no ``ModifyCost`` static for free_spell_storm's
# self-discount read.
_PER_SPELL_SELF_DISCOUNT_RX = re.compile(
    r"\bthis spell costs \{\d+\} less to cast for each other spell cast this turn\b",
    re.IGNORECASE,
)


def _per_spell_self_discount_parked(tree: ConceptTree) -> bool:
    return _says(_PER_SPELL_SELF_DISCOUNT_RX, tree.residues("static_structure"))


_V0_131_CENSUS = "MTGJSON + phase v0.131.0 card-data, 2026-11-24"

BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            *(
                Bridge(
                    bridge_id=f"those_cards_reanimation_parked_{key}",
                    key=key,
                    kind="upstream_parse_failure",
                    todo=_upstream(
                        "Revivify's d20 row 'Return those cards from your "
                        "graveyard to the battlefield', an unrecognized_clause_head "
                        "residue whose 'those cards' (the creature cards of the "
                        "row before) no recovered node carries. Retires on the bump "
                        "that types the d20 rows"
                    ),
                    census=f"1 hit / the legal corpus (Revivify), {_V0_131_CENSUS}",
                    pins=("Revivify",),
                    gap=_those_cards_reanimation_parked,
                    match=_oracle_match(_THOSE_CARDS_REANIMATED_RX),
                    subject=subject,
                )
                for key, subject in (
                    ("permanent_recast", "reanimate"),
                    ("creature_recursion", "battlefield"),
                )
            ),
            Bridge(
                bridge_id="yours_untargetable_parked",
                key="board_protection",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "'creatures / permanents you control can't be the targets of "
                    "blue or black spells', an unrecognized_clause_head residue "
                    "(Autumn's Veil, Display of Dominance; a Shroud / Hexproof "
                    "grant at v0.118.0). Retires on the bump that types the "
                    "targeting restriction"
                ),
                census=(
                    "2 hits / the legal corpus (Autumn's Veil, Display of "
                    f"Dominance), {_V0_131_CENSUS}"
                ),
                pins=("Autumn's Veil", "Display of Dominance"),
                gap=_yours_untargetable_parked,
                match=_yours_untargetable_parked,
            ),
            Bridge(
                bridge_id="per_spell_self_discount_parked",
                key="free_spell_storm",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "Thrasta, Tempest's Roar's 'This spell costs {3} less to cast "
                    "for each other spell cast this turn', a static_structure "
                    "residue (no ModifyCost static). Retires on the bump that "
                    "types the self-discount"
                ),
                census=(
                    "1 hit / the legal corpus (Thrasta, Tempest's Roar), "
                    f"{_V0_131_CENSUS}"
                ),
                pins=("Thrasta, Tempest's Roar",),
                gap=_per_spell_self_discount_parked,
                match=_per_spell_self_discount_parked,
            ),
        )
    }
)


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="energy_gain_replacement_parked",
                key="energy_makers",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "Izzet Generatorium's 'If you would get one or more {E}, you "
                    "get that many plus one {E} instead', an Unimplemented "
                    "replacement_structure residue. Retires on the bump that "
                    "types the energy-gain replacement"
                ),
                census=(
                    "1 hit / the legal corpus (Izzet Generatorium; its oracle "
                    "idiom is its own), phase v0.118.0 card-data, 2026-11-01"
                ),
                pins=("Izzet Generatorium",),
                gap=_energy_plus_one_parked,
                match=_energy_plus_one_parked,
            ),
        )
    }
)


# ── The removal keys as views over the links (ADR-0070, "the removal lanes become
# labels, part one") ──────────────────────────────────────────────────────────
# A removal key's lane emits on the leave links in its view (``links.labels``,
# ``KEY_VIEWS``). A card whose removal clause the lane read and the links do not
# keeps its key by one of these rows, gap-gated on the card having no link in the
# key's view, so a row stands down once the links read its clause.

_REMOVAL_KEYS_CENSUS = "MTGJSON + phase v0.133.0 card-data, 2026-12-14"


def _no_view_link(tree: ConceptTree, key: str) -> bool:
    """No leave link of the card is in the view of the removal key ``key``
    (``links.labels.KEY_VIEWS``): the gap every removal-key row is gated on,
    so a row stands down once the links read its clause."""
    # Imported here: ``links.deaths`` imports ``lanes._shared``, which the lanes
    # package (and so this module's import chain) is still initializing.
    from mtg_utils._analysis.links.labels import key_view_links

    return not key_view_links(tree, key)


def _no_until_leaves_link(tree: ConceptTree) -> bool:
    """No leave link of the card is in the ``exile_until_leaves`` key's view
    (``links.labels.exiles_until_it_leaves``)."""
    return _no_view_link(tree, "exile_until_leaves")


# Hixus, Prison Warden: "Whenever a creature deals combat damage to you, if Hixus
# entered this turn, exile that creature until Hixus leaves the battlefield." The
# links read a trigger's own object only on the events that find it on the
# battlefield (``deaths._EVENTS_ON_THE_BATTLEFIELD``: becoming a target, blocking,
# becoming blocked, being tapped for mana); combat damage to you is none of them,
# so no leave link carries the exile of the attacker (CR 610.3).
_COMBAT_DAMAGE_EXILE_UNTIL_RX = re.compile(
    r"\bwhenever a creature deals combat damage to you, if [^.]+ entered this "
    r"turn, exile that creature until [^.]+ leaves the battlefield",
    re.IGNORECASE,
)

# Cloak and Dagger, Entwined: "You may exile a nonland card from their hand or the
# chosen creature until Cloak and Dagger leave the battlefield." Phase v0.133.0
# types the exile's object as an ``Or`` of a card in the target opponent's hand and
# the ability's second target (``ParentTargetSlot`` 1, "up to one target creature
# they control", on the battlefield); the links read the creature arm as no
# permanent, so no leave link carries its exile.
_HAND_OR_CREATURE_EXILE_RX = re.compile(
    r"\bexile a nonland card from their hand or the chosen creature until\b",
    re.IGNORECASE,
)


def _no_exile_removal_link(tree: ConceptTree) -> bool:
    """No leave link of the card is in the ``exile_removal`` key's view
    (``links.labels.exiles_one``)."""
    return _no_view_link(tree, "exile_removal")


# Five single-target exiles phase v0.133.0 parks whole as a residue the recovery
# grammar reads as an exile (``recovered_by`` "exile") and the leave walk holds,
# reading no recovered exile (ADR-0070, "link gaps before the removal labels"):
# Krond the Dawn-Clad's "if it's enchanted, exile target permanent", O-Kagachi,
# Vengeful Kami's "if that player attacked you during their last turn, exile
# target nonland permanent that player controls", Stalking Leonin's "Exile target
# creature that's attacking you if it's controlled by the chosen player", Time to
# Reflect's "Exile target creature that blocked or was blocked by a Zombie this
# turn" and Kaya, Spirits' Justice's "For each other player, exile up to one target
# creature that player controls" (her own creature's exile, the clause before it,
# is a link, and only of yours).
_PARKED_TARGET_EXILE_RX = re.compile(
    r"\b(?:if it's enchanted, exile target permanent"
    r"|if that player attacked you during their last turn, exile target nonland "
    r"permanent that player controls"
    r"|exile target creature that's attacking you if it's controlled by the chosen "
    r"player"
    r"|exile target creature that blocked or was blocked by a [^.]+ this turn"
    r"|for each other player, exile up to one target creature that player "
    r"controls)\b",
    re.IGNORECASE,
)


def _parked_target_exile(tree: ConceptTree) -> bool:
    return _says(_PARKED_TARGET_EXILE_RX, tree.residues())


def _parked_target_exile_unlinked(tree: ConceptTree) -> bool:
    return _parked_target_exile(tree) and _no_exile_removal_link(tree)


# Dispatch: "Tap target creature. Metalcraft — If you control three or more
# artifacts, exile that creature." Phase writes the ability-word sentence as an
# ability of its own whose "that creature" points back at the first ability's
# target, which the leave walk does not follow across abilities.
_METALCRAFT_EXILE_RX = re.compile(
    r"\bmetalcraft — if you control three or more artifacts, exile that creature\b",
    re.IGNORECASE,
)

# Six-Sided Die: "Choose target creature. Roll a six-sided die. ... 5 — Destroy it.
# 6 — Exile it." The leave walk reads the destroy row's "it" as the chosen
# creature and not the exile row's.
_DIE_ROW_EXILE_RX = re.compile(r"\b6 — exile it\b", re.IGNORECASE)


def _no_fight_link(tree: ConceptTree) -> bool:
    """No leave link of the card is in the ``fight_makers`` key's view
    (``links.labels.fights``)."""
    return _no_view_link(tree, "fight_makers")


# Gimli, Mournful Avenger: "When this ability resolves for the third time this
# turn, Gimli fights up to one target creature you don't control." Phase v0.133.0
# parks the reflexive trigger whole; the leave walk holds a recovered clause that
# opens on an event of its own (``deaths._recovered_held``: its count is a
# condition the record cannot hold), so no leave link carries the fight.
_THIRD_RESOLUTION_FIGHT_RX = re.compile(
    r"\bwhen this ability resolves for the third time this turn, [^.]+ fights up "
    r"to one target creature you don't control\b",
    re.IGNORECASE,
)


def _third_resolution_fight(tree: ConceptTree) -> bool:
    return _says(_THIRD_RESOLUTION_FIGHT_RX, tree.residues())


def _third_resolution_fight_unlinked(tree: ConceptTree) -> bool:
    return _third_resolution_fight(tree) and _no_fight_link(tree)


# Mythos of Illuna: "If {R}{G} was spent to cast this spell, instead create a token
# that's a copy of that permanent, except the token has 'When this token enters, if
# it's a creature, it fights up to one target creature you don't control.'" The
# leave walk reads no fight the "instead" copy's added trigger sets up.
_COPY_TOKEN_FIGHT_RX = re.compile(
    r"except the token has \"when this token enters, if it's a creature, it fights "
    r"up to one target creature you don't control",
    re.IGNORECASE,
)

# Prepare // Fight's Aftermath half (CR 702.127a): "Target creature you control
# fights target creature an opponent controls." Phase has no record of the Fight
# face, so its text-only tree carries no link.
_YOURS_FIGHTS_THEIRS_RX = re.compile(
    r"\btarget creature you control fights target creature an opponent controls\b",
    re.IGNORECASE,
)


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="combat_damage_exile_until_leaves_unread",
                key="exile_until_leaves",
                kind="grammar_straggler",
                todo=(
                    "the links' frontier (ADR-0070): a trigger's own object is read "
                    "only on the events deaths._EVENTS_ON_THE_BATTLEFIELD names, and "
                    "'Whenever a creature deals combat damage to you' is not among "
                    "them; retires when the links read that event's object (the "
                    "exiled attacker) and the trigger's 'entered this turn' condition"
                ),
                census=(
                    "1 hit / every card the bulk holds (Hixus, Prison Warden), "
                    f"{_REMOVAL_KEYS_CENSUS}"
                ),
                pins=("Hixus, Prison Warden",),
                gap=_no_until_leaves_link,
                match=_oracle_match(_COMBAT_DAMAGE_EXILE_UNTIL_RX),
            ),
            *_with_crime_twin(
                Bridge(
                    bridge_id="hand_or_creature_exile_unread",
                    key="exile_until_leaves",
                    kind="grammar_straggler",
                    todo=(
                        "the links' frontier (ADR-0070): Cloak and Dagger, Entwined's "
                        "exile of 'a nonland card from their hand or the chosen "
                        "creature' is an Or whose creature arm is the ability's "
                        "second target (ParentTargetSlot 1); retires when the leave "
                        "walk reads a target slot inside an Or as the permanent it "
                        "names"
                    ),
                    census=(
                        "1 hit / every card the bulk holds (Cloak and Dagger, "
                        f"Entwined), {_REMOVAL_KEYS_CENSUS}"
                    ),
                    pins=("Cloak and Dagger, Entwined",),
                    gap=_no_until_leaves_link,
                    match=_oracle_match(_HAND_OR_CREATURE_EXILE_RX),
                ),
            ),
            *_with_crime_twin(
                Bridge(
                    bridge_id="parked_target_exile_unread",
                    key="exile_removal",
                    kind="upstream_parse_failure",
                    todo=_upstream(
                        "five single-target exiles parked whole (unparsed conditions, "
                        "a secret choice, a per-player target): Krond the Dawn-Clad, "
                        "O-Kagachi, Vengeful Kami, Stalking Leonin, Time to Reflect, "
                        "Kaya, Spirits' Justice. Retires card by card on the bump that "
                        "types each exile, or once the leave walk reads a recovered "
                        "exile of a target permanent (the link then carries it)"
                    ),
                    census=(
                        "5 hits / every card the bulk holds, one a clause (Krond the "
                        "Dawn-Clad, O-Kagachi, Vengeful Kami, Stalking Leonin, Time to "
                        f"Reflect, Kaya, Spirits' Justice), {_REMOVAL_KEYS_CENSUS}"
                    ),
                    pins=(
                        "Krond the Dawn-Clad",
                        "O-Kagachi, Vengeful Kami",
                        "Stalking Leonin",
                        "Time to Reflect",
                        "Kaya, Spirits' Justice",
                    ),
                    gap=_parked_target_exile_unlinked,
                    match=_parked_target_exile,
                ),
            ),
            *_with_crime_twin(
                Bridge(
                    bridge_id="metalcraft_exile_back_reference_unread",
                    key="exile_removal",
                    kind="grammar_straggler",
                    todo=(
                        "the links' frontier (ADR-0070): Dispatch's 'exile that "
                        "creature' is an ability of its own whose ParentTarget is the "
                        "first ability's target; retires when the leave walk follows a "
                        "back-reference to an earlier ability's target"
                    ),
                    census=(
                        "1 hit / every card the bulk holds (Dispatch), "
                        f"{_REMOVAL_KEYS_CENSUS}"
                    ),
                    pins=("Dispatch",),
                    gap=_no_exile_removal_link,
                    match=_oracle_match(_METALCRAFT_EXILE_RX),
                ),
            ),
            *_with_crime_twin(
                Bridge(
                    bridge_id="die_row_exile_back_reference_unread",
                    key="exile_removal",
                    kind="grammar_straggler",
                    todo=(
                        "the links' frontier (ADR-0070): Six-Sided Die's '6 — Exile "
                        "it' is an ability of its own whose ParentTarget is the chosen "
                        "creature, which the leave walk reads for the destroy row and "
                        "not the exile; retires when it reads the exile row's 'it'"
                    ),
                    census=(
                        "1 hit / every card the bulk holds (Six-Sided Die), "
                        f"{_REMOVAL_KEYS_CENSUS}"
                    ),
                    pins=("Six-Sided Die",),
                    gap=_no_exile_removal_link,
                    match=_oracle_match(_DIE_ROW_EXILE_RX),
                ),
            ),
            *_with_crime_twin(
                Bridge(
                    bridge_id="third_resolution_fight_parked",
                    key="fight_makers",
                    kind="upstream_parse_failure",
                    todo=_upstream(
                        "Gimli, Mournful Avenger's reflexive 'When this ability "
                        "resolves for the third time this turn, Gimli fights up to one "
                        "target creature you don't control', an Unimplemented residue. "
                        "Retires on the bump that types the reflexive trigger and its "
                        "count, or once the leave walk reads the recovered clause"
                    ),
                    census=(
                        "1 hit / every card the bulk holds (Gimli, Mournful Avenger), "
                        f"{_REMOVAL_KEYS_CENSUS}"
                    ),
                    pins=("Gimli, Mournful Avenger",),
                    gap=_third_resolution_fight_unlinked,
                    match=_third_resolution_fight,
                ),
            ),
            *_with_crime_twin(
                Bridge(
                    bridge_id="copy_token_fight_instead_unread",
                    key="fight_makers",
                    kind="grammar_straggler",
                    todo=(
                        "the links' frontier (ADR-0070): the fight Mythos of Illuna's "
                        "'instead' token copy is given ('When this token enters, if "
                        "it's a creature, it fights up to one target creature you "
                        "don't control') has no leave link; retires when the leave "
                        "walk reads the trigger an 'instead' copy adds"
                    ),
                    census=(
                        "1 hit / every card the bulk holds (Mythos of Illuna), "
                        f"{_REMOVAL_KEYS_CENSUS}"
                    ),
                    pins=("Mythos of Illuna",),
                    gap=_no_fight_link,
                    match=_oracle_match(_COPY_TOKEN_FIGHT_RX),
                ),
            ),
            *_with_crime_twin(
                Bridge(
                    bridge_id="fight_aftermath_face_missing",
                    key="fight_makers",
                    kind="missing_face",
                    todo=_upstream(
                        "phase has no record of Prepare // Fight's Fight half, so its "
                        "fight reaches no tree but the text-only one. Retires when "
                        "phase emits the face (the leave link then reads it)"
                    ),
                    census=(
                        "1 hit / the text-only faces of every card the bulk holds "
                        f"(Prepare // Fight), {_REMOVAL_KEYS_CENSUS}"
                    ),
                    pins=("Prepare // Fight",),
                    gap=_missing_face_gap,
                    match=_oracle_match(_YOURS_FIGHTS_THEIRS_RX),
                ),
            ),
        )
    }
)


# ── The removal keys as views over the links, part two: ``bounce_tempo`` (ADR-0070,
# "the removal lanes become labels, part two") ─────────────────────────────────
# A permanent another player can control returned to its owner's hand: the lane
# emits on the leave links in ``links.labels.bounces``. A card whose return the
# lane read and the links do not keeps the key by one of these rows, gap-gated on
# the card having no link in the view.


def _no_bounce_link(tree: ConceptTree) -> bool:
    """No leave link of the card is in the ``bounce_tempo`` key's view
    (``links.labels.bounces``)."""
    return _no_view_link(tree, "bounce_tempo")


# Four returns of "those" or "the other" a choice before them made, phase's
# ``Bounce`` of a ``TrackedSet`` with no stated origin: Barrin's Spite's "Their
# controller chooses and sacrifices one of them. Return the other to its owner's
# hand", Run Away Together's "Choose two target creatures controlled by
# different players. Return those creatures to their owners' hands", Planar
# Overlay's "Each player chooses a land they control of each basic land type.
# Return those lands to their owners' hands" and Summon: Valefor's chapter I,
# "Each opponent chooses a creature with the greatest mana value among creatures
# they control. Return those creatures to their owners' hands". The leave walk
# takes a move with no stated origin off the battlefield only where its target
# names a permanent (``deaths._moves_to`` over ``_names_a_permanent``), and a
# ``TrackedSet`` names none, so no leave link carries the return.
_TRACKED_SET_BOUNCE_RX = re.compile(
    r"\b(?:their controller chooses and sacrifices one of them\. return the other "
    r"to its owner's hand"
    r"|choose two target creatures controlled by different players\. return those "
    r"creatures to their owners' hands"
    r"|each player chooses a land they control of each basic land type\. return "
    r"those lands to their owners' hands"
    r"|each opponent chooses a creature with the greatest mana value among "
    r"creatures they control\. return those creatures to their owners' hands)",
    re.IGNORECASE,
)

# Contempt: "When enchanted creature attacks, return it and this Aura to their
# owners' hands at end of combat." Dissipation Field: "Whenever a permanent deals
# damage to you, return it to its owner's hand." The links read a trigger's own
# object only on the events that find it on the battlefield
# (``deaths._EVENTS_ON_THE_BATTLEFIELD``: becoming a target, blocking, becoming
# blocked, being tapped for mana); attacking and dealing damage to you are none
# of them, so no leave link carries the return (Contempt's own return is a link,
# of the card itself).
_TRIGGER_OBJECT_BOUNCE_RX = re.compile(
    r"\b(?:when enchanted creature attacks, return it and this aura to their "
    r"owners' hands"
    r"|whenever a permanent deals damage to you, return it to its owner's hand)",
    re.IGNORECASE,
)

# Decoy Gambit: "For each opponent, choose up to one target creature that player
# controls, then return that creature to its owner's hand unless its controller
# has you draw a card." Phase v0.133.0 writes the ability as a ``Bounce`` of
# ``ParentTarget`` repeated for each opponent, with no choice before it: the
# targeted creature is lost, so the return names no permanent.
_PER_OPPONENT_BOUNCE_RX = re.compile(
    r"\bfor each opponent, choose up to one target creature that player controls, "
    r"then return that creature to its owner's hand\b",
    re.IGNORECASE,
)

# Raise the Palisade: "Choose a creature type. Return all creatures that aren't of
# the chosen type to their owners' hands." Phase types the return's object as an
# ``And`` of creatures and a ``Not`` of the chosen type; the leave walk reads an
# ``And`` as naming a permanent only where every arm names one
# (``deaths._names_a_permanent``), and the ``Not`` arm names none.
_CHOSEN_TYPE_EXCEPTION_BOUNCE_RX = re.compile(
    r"\breturn all creatures that aren't of the chosen type to their owners' hands\b",
    re.IGNORECASE,
)

# Two returns phase v0.133.0 parks whole as a residue the recovery grammar reads
# as a return to a hand (``recovered_by`` "bounce"), for which the leave walk has
# no route (``deaths.RECOVERED_ROUTES``: destroy, sacrifice, damage, fight):
# Consuming Tide's "Return all nonland permanents not chosen this way to their
# owners' hands" and Psychic Pickpocket's reflexive "When it connives this way,
# return up to one target nonland permanent to its owner's hand".
_PARKED_MASS_BOUNCE = (
    r"return all nonland permanents not chosen this way to their owners' hands"
)
_PARKED_BOUNCE_RX = re.compile(
    rf"\b(?:{_PARKED_MASS_BOUNCE}"
    r"|when it connives this way, return up to one target nonland permanent to its "
    r"owner's hand)",
    re.IGNORECASE,
)
#: Consuming Tide's clause alone: the ``mass_bounce`` twin's read.
_PARKED_MASS_BOUNCE_RX = re.compile(rf"\b{_PARKED_MASS_BOUNCE}", re.IGNORECASE)


def _parked_bounce(tree: ConceptTree) -> bool:
    return _says(_PARKED_BOUNCE_RX, tree.residues())


def _parked_bounce_unlinked(tree: ConceptTree) -> bool:
    return _parked_bounce(tree) and _no_bounce_link(tree)


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="tracked_set_bounce_unread",
                key="bounce_tempo",
                kind="grammar_straggler",
                todo=(
                    "the links' frontier (ADR-0070): a Bounce of a TrackedSet a "
                    "choice before it made names no permanent "
                    "(deaths._names_a_permanent), so deaths._moves_to takes no "
                    "move off the battlefield; retires card by card when the leave "
                    "walk reads the set the choice made as the permanents it names"
                ),
                census=(
                    "4 hits / every card the bulk holds, one a clause (Barrin's "
                    "Spite, Run Away Together, Planar Overlay, Summon: Valefor), "
                    f"{_REMOVAL_KEYS_CENSUS}"
                ),
                pins=(
                    "Barrin's Spite",
                    "Run Away Together",
                    "Planar Overlay",
                    "Summon: Valefor",
                ),
                gap=_no_bounce_link,
                match=_oracle_match(_TRACKED_SET_BOUNCE_RX),
            ),
            Bridge(
                bridge_id="trigger_object_bounce_unread",
                key="bounce_tempo",
                kind="grammar_straggler",
                todo=(
                    "the links' frontier (ADR-0070): a trigger's own object is read "
                    "only on the events deaths._EVENTS_ON_THE_BATTLEFIELD names; "
                    "an enchanted creature attacking (Contempt) and a permanent "
                    "dealing damage to you (Dissipation Field) are not among them; "
                    "retires when the links read those events' objects"
                ),
                census=(
                    "2 hits / every card the bulk holds, one a clause (Contempt, "
                    f"Dissipation Field), {_REMOVAL_KEYS_CENSUS}"
                ),
                pins=("Contempt", "Dissipation Field"),
                gap=_no_bounce_link,
                match=_oracle_match(_TRIGGER_OBJECT_BOUNCE_RX),
            ),
            *_with_crime_twin(
                Bridge(
                    bridge_id="per_opponent_target_bounce_dropped",
                    key="bounce_tempo",
                    kind="upstream_parse_failure",
                    todo=_upstream(
                        "Decoy Gambit's 'For each opponent, choose up to one target "
                        "creature that player controls, then return that creature' is "
                        "a Bounce of ParentTarget repeated for each opponent with the "
                        "targeted creature dropped. Retires on the bump that types the "
                        "per-opponent target (the leave link then reads it)"
                    ),
                    census=(
                        "1 hit / every card the bulk holds (Decoy Gambit), "
                        f"{_REMOVAL_KEYS_CENSUS}"
                    ),
                    pins=("Decoy Gambit",),
                    gap=_no_bounce_link,
                    match=_oracle_match(_PER_OPPONENT_BOUNCE_RX),
                ),
            ),
            Bridge(
                bridge_id="negated_type_bounce_unread",
                key="bounce_tempo",
                kind="grammar_straggler",
                todo=(
                    "the links' frontier (ADR-0070): deaths._names_a_permanent "
                    "reads an And as naming a permanent only where every arm "
                    "names one, and Raise the Palisade's Not arm (creatures not of "
                    "the chosen type) names none; retires when it reads a Not arm "
                    "as no bar to the type the other arms name"
                ),
                census=(
                    "1 hit / every card the bulk holds (Raise the Palisade), "
                    f"{_REMOVAL_KEYS_CENSUS}"
                ),
                pins=("Raise the Palisade",),
                gap=_no_bounce_link,
                match=_oracle_match(_CHOSEN_TYPE_EXCEPTION_BOUNCE_RX),
            ),
            Bridge(
                bridge_id="parked_bounce_unread",
                key="bounce_tempo",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "two returns to a hand parked whole: Consuming Tide's 'Return "
                    "all nonland permanents not chosen this way to their owners' "
                    "hands' and Psychic Pickpocket's reflexive 'When it connives "
                    "this way, return up to one target nonland permanent'. Retires "
                    "card by card on the bump that types each return, or once the "
                    "leave walk reads a recovered return to a hand "
                    "(deaths.RECOVERED_ROUTES)"
                ),
                census=(
                    "2 hits / every card the bulk holds, one a clause (Consuming "
                    f"Tide, Psychic Pickpocket), {_REMOVAL_KEYS_CENSUS}"
                ),
                pins=("Consuming Tide", "Psychic Pickpocket"),
                gap=_parked_bounce_unlinked,
                match=_parked_bounce,
            ),
        )
    }
)


# ── The board-wipe keys as views over the links, part one: ``mass_bounce`` (ADR-0070,
# "the board-wipe lanes become labels, part one") ──────────────────────────────
# Every permanent a filter names returned to its owner's hand: the lane emits on
# the leave links in ``links.labels.bounces_en_masse``. The two mass returns the
# ``bounce_tempo`` rows above keep for the links' frontier keep this key too, each
# by a twin gap-gated on the card having no link in this key's view: Raise the
# Palisade's return of the creatures not of the chosen type (the ``Not`` arm
# ``deaths._names_a_permanent`` reads as naming none) and Consuming Tide's parked
# "Return all nonland permanents not chosen this way" (Psychic Pickpocket's
# parked return, of one permanent, is no sweep and takes no twin).


def _no_mass_bounce_link(tree: ConceptTree) -> bool:
    """No leave link of the card is in the ``mass_bounce`` key's view
    (``links.labels.bounces_en_masse``)."""
    return _no_view_link(tree, "mass_bounce")


def _parked_mass_bounce(tree: ConceptTree) -> bool:
    return _says(_PARKED_MASS_BOUNCE_RX, tree.residues())


def _parked_mass_bounce_unlinked(tree: ConceptTree) -> bool:
    return _parked_mass_bounce(tree) and _no_mass_bounce_link(tree)


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="negated_type_mass_bounce_unread",
                key="mass_bounce",
                kind="grammar_straggler",
                todo=(
                    "the links' frontier (ADR-0070): the mass_bounce twin of "
                    "negated_type_bounce_unread (Raise the Palisade's Not arm names "
                    "no permanent to deaths._names_a_permanent); retires with it"
                ),
                census=(
                    "1 hit / every card the bulk holds (Raise the Palisade), "
                    f"{_REMOVAL_KEYS_CENSUS}"
                ),
                pins=("Raise the Palisade",),
                gap=_no_mass_bounce_link,
                match=_oracle_match(_CHOSEN_TYPE_EXCEPTION_BOUNCE_RX),
                scope="any",
            ),
            Bridge(
                bridge_id="parked_mass_bounce_unread",
                key="mass_bounce",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "the mass_bounce twin of parked_bounce_unread: Consuming Tide's "
                    "'Return all nonland permanents not chosen this way to their "
                    "owners' hands' parked whole. Retires on the bump that types "
                    "the return, or once the leave walk reads a recovered return "
                    "to a hand (deaths.RECOVERED_ROUTES)"
                ),
                census=(
                    "1 hit / every card the bulk holds (Consuming Tide), "
                    f"{_REMOVAL_KEYS_CENSUS}"
                ),
                pins=("Consuming Tide",),
                gap=_parked_mass_bounce_unlinked,
                match=_parked_mass_bounce,
                scope="any",
            ),
        )
    }
)


# ── The board-wipe keys as views over the links, part two: ``mass_removal`` (ADR-0070,
# "the board-wipe lanes become labels, part two") ─────────────────────────────
# A board wipe: the lane emits on the leave links in ``links.labels.sweeps_away``
# (and its ``creature`` subject on ``kills_en_masse``). Two shapes of mass exile
# the links cannot read keep the key, each gap-gated on the card having no link in
# the key's view: a typed mass exile of "all other" creatures, whose ``And``
# filter holds a ``Not`` arm (Avatar's Wrath's "airbend all other creatures":
# ``deaths._names_a_permanent`` reads a ``Not`` arm as naming no permanent, as for
# Raise the Palisade's return), and a parked mass exile the recovery grammar reads
# as every permanent of a swept type (Sculpted Sunburst's "exile each creature not
# chosen by any player this way", Selective Obliteration's "exile each permanent
# unless it's colorless or it's only the color its controller chose"), which the
# leave walk's recovered routes (``deaths.RECOVERED_ROUTES``) do not read. Path of
# Mettle's and Catastrophe's older rows above keep their keys as before. Neither
# shape's creatures die, so neither row serves the ``creature`` subject.


def _no_mass_removal_link(tree: ConceptTree) -> bool:
    """No leave link of the card is in the ``mass_removal`` key's view
    (``links.labels.sweeps_away``)."""
    return _no_view_link(tree, "mass_removal")


def _negated_arm_mass_exile(tree: ConceptTree) -> bool:
    """A typed ``ChangeZoneAll`` from the battlefield to exile whose filter is
    an ``And`` holding a ``Not`` arm ("all other creatures")."""
    from mtg_utils._card_ir.crosswalk.reads import change_zone_dirs

    for c in tree.iter_concepts():
        if tag_of(c.node) != "ChangeZoneAll":
            continue
        if change_zone_dirs(c.node) != ("Battlefield", "Exile"):
            continue
        filt = effect_filter(c.node)
        if tag_of(filt) == "And" and any(
            tag_of(arm) == "Not" for arm in list_field(filt, "filters")
        ):
            return True
    return False


def _negated_arm_mass_exile_unlinked(tree: ConceptTree) -> bool:
    return _negated_arm_mass_exile(tree) and _no_mass_removal_link(tree)


#: The recovered verb a parked mass exile is read off.
_EXILE_VERB: frozenset[str] = frozenset({"exile"})


def _parked_mass_exile(tree: ConceptTree) -> bool:
    """A parked exile the recovery grammar marks as reaching every permanent
    of a swept type (``reads.recovered_each_permanent``)."""
    from mtg_utils._card_ir.crosswalk import SWEPT_PERMANENT_TYPES
    from mtg_utils._card_ir.crosswalk.reads import recovered_each_permanent

    return any(
        recovered_each_permanent(c, verbs=_EXILE_VERB, types=SWEPT_PERMANENT_TYPES)
        for c in tree.iter_concepts()
    )


def _parked_mass_exile_unlinked(tree: ConceptTree) -> bool:
    return _parked_mass_exile(tree) and _no_mass_removal_link(tree)


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="negated_arm_mass_exile_unread",
                key="mass_removal",
                kind="grammar_straggler",
                todo=(
                    "the links' frontier (ADR-0070): a mass exile whose filter "
                    "holds a Not arm names no permanent to "
                    "deaths._names_a_permanent (Avatar's Wrath's 'airbend all "
                    "other creatures'); retires once the leave walk reads the arm"
                ),
                census=(
                    "1 hit / every card the bulk holds (Avatar's Wrath), "
                    f"{_REMOVAL_KEYS_CENSUS}"
                ),
                pins=("Avatar's Wrath",),
                gap=_negated_arm_mass_exile_unlinked,
                match=_negated_arm_mass_exile,
            ),
            Bridge(
                bridge_id="parked_mass_exile_unread",
                key="mass_removal",
                kind="grammar_straggler",
                todo=(
                    "the links' frontier (ADR-0070): the recovery grammar reads a "
                    "parked mass exile as every permanent of a swept type "
                    "(Sculpted Sunburst, Selective Obliteration) and the leave "
                    "walk reads no recovered exile (deaths.RECOVERED_ROUTES); "
                    "retires once it does, or on the bump that types the exile"
                ),
                census=(
                    "3 hits / every card the bulk holds (Sculpted Sunburst, "
                    "Selective Obliteration; Sunimret, legal nowhere), "
                    f"{_REMOVAL_KEYS_CENSUS}"
                ),
                pins=("Sculpted Sunburst", "Selective Obliteration"),
                gap=_parked_mass_exile_unlinked,
                match=_parked_mass_exile,
            ),
        )
    }
)


# ── The blink maker key as a view over the links (ADR-0070, "the blink lanes become
# labels: the maker key and the self-blink key") ─────────────────────────────
# ``blink_flicker|you|enabler`` is emitted on the leave links in
# ``links.labels.blinks_others``. A card whose blink of another permanent of
# yours the links do not read keeps the key by one of these rows, gap-gated on
# the card having no link in the view.

_BLINK_KEYS_CENSUS = "MTGJSON + phase v0.133.0 card-data, 2026-12-14"


def _no_blink_maker_link(tree: ConceptTree) -> bool:
    """No leave link of the card is in the ``blink_flicker`` key's view
    (``links.labels.blinks_others``, read per tree as the card reads it)."""
    # Imported here, as in ``_no_view_link``: the lanes package is initializing.
    from mtg_utils._analysis.links.labels import blink_key_view_links

    return not blink_key_view_links(tree, "blink_flicker")


# Kaya, Ghost Assassin's [0]: "Exile Kaya or up to one target creature. Return that
# card to the battlefield under its owner's control at the beginning of your next
# upkeep." Phase v0.133.0 types the exile as one of the card itself (a
# ``ChangeZone`` of ``SelfRef``) with no target for the creature arm, so her one
# link is a self-blink and the creature she can exile, either side's, is none.
_SELF_OR_CREATURE_EXILE_RX = re.compile(
    r"\bexile [^.]+ or up to one target creature\. return that card to the "
    r"battlefield under its owner's control\b",
    re.IGNORECASE,
)

# Frenetic Sliver: 'All Slivers have "{0}: If this permanent is on the battlefield,
# flip a coin. If you win the flip, exile this permanent and return it to the
# battlefield under its owner's control at the beginning of the next end step. If
# you lose the flip, sacrifice it."' The shared effect walk drops a coin flip's
# outcomes as the card's own drawback (``reads.is_own_drawback``), so the granted
# self-blink each other Sliver of yours holds makes no link.
_FLIP_GATED_GRANTED_BLINK_RX = re.compile(
    r"\bflip a coin\. if you win the flip, exile this permanent and return it to "
    r"the battlefield under its owner's control\b",
    re.IGNORECASE,
)

# Cosmic Intervention: "If a permanent you control would be put into a graveyard
# from the battlefield this turn, exile it instead. Return it to the battlefield
# under its owner's control at the beginning of the next end step." No link shape
# holds a replacement that changes where a leaving permanent goes (CR 614.1a), and
# phase v0.133.0 writes the replaced permanent's exile as one of the card itself.
_REPLACEMENT_BLINK_RX = re.compile(
    r"\bif a permanent you control would be put into a graveyard from the "
    r"battlefield this turn, exile it instead\. return it to the battlefield under "
    r"its owner's control\b",
    re.IGNORECASE,
)

# Gossip's Talent's level 3: "Whenever a creature you control deals combat damage
# to a player, you may exile it, then return it to the battlefield under its
# owner's control." The links read a trigger's own object only on the events that
# find it on the battlefield (``deaths._EVENTS_ON_THE_BATTLEFIELD``); combat damage
# to a player is none of them, so no leave link carries the blink.
_COMBAT_DAMAGE_BLINK_RX = re.compile(
    r"\bwhenever a creature you control deals combat damage to a player, you may "
    r"exile it, then return it to the battlefield under its owner's control\b",
    re.IGNORECASE,
)

# ── The removal keys as views over the links, part three: the ``removal`` key
# (ADR-0070, "the removal lanes become labels, part three") ───────────────────
# One permanent another player controls made to leave by destroying it, damage to
# a creature or a battle, a tuck, a toughness change an effect hands out or a
# sacrifice of a target its controller must make: the lane emits on the leave
# links in ``links.labels.removes_one``, and ``removal|you|target`` where one is
# targeted. A card whose removal the lane read and the links do not keeps the key
# by one of these rows, gap-gated on the card having no link in the view; every
# card here targets its permanent, so each row has a ``target`` twin
# (:func:`_removal_rows`).


def _no_removal_link(tree: ConceptTree) -> bool:
    """No leave link of the card is in the ``removal`` key's view
    (``links.labels.removes_one``)."""
    return _no_view_link(tree, "removal")


def _removal_rows(bridge: Bridge) -> tuple[Bridge, Bridge, Bridge]:
    """A ``removal`` row, its twin emitting ``removal|you|target`` (the card's
    text targets the permanent it removes) and its ``crime_makers`` twin
    (:func:`_with_crime_twin`): one gap, one match, one retirement, three
    idents."""
    return (
        *_with_crime_twin(bridge),
        replace(bridge, bridge_id=f"{bridge.bridge_id}_target", subject="target"),
    )


# Four removals phase v0.133.0 parks whole in a clause that opens on an event of
# its own, which the leave walk holds (``deaths._recovered_held``: what it does
# happens only as that event does, a condition no record holds): Argentum
# Masticore's reflexive "When you discard a card this way, destroy target nonland
# permanent an opponent controls ...", and three burns: Chomping Mastasaur's
# reflexive "When you discard a card this way, ~ deals damage ... to any target",
# Keranos, God of Storms's "Whenever you reveal a nonland card this way, ~ deals 3
# damage to any target" and Magma Pummeler's "When one or more counters are
# removed from ~ this way, it deals that much damage to any target".
_EVENT_OPENED_PARKED_DESTROY_RX = re.compile(
    r"\bwhen you discard a card this way, destroy target nonland permanent an "
    r"opponent controls\b",
    re.IGNORECASE,
)
_EVENT_OPENED_PARKED_DAMAGE_RX = re.compile(
    r"\b(?:when you discard a card this way, ~ deals damage equal to the discarded "
    r"card's mana value to any target"
    r"|whenever you reveal a nonland card this way, ~ deals 3 damage to any target"
    r"|when one or more counters are removed from ~ this way, it deals that much "
    r"damage to any target)",
    re.IGNORECASE,
)


def _event_opened_parked_destroy(tree: ConceptTree) -> bool:
    return _says(_EVENT_OPENED_PARKED_DESTROY_RX, tree.residues())


def _event_opened_parked_destroy_unlinked(tree: ConceptTree) -> bool:
    return _event_opened_parked_destroy(tree) and _no_removal_link(tree)


def _event_opened_parked_damage(tree: ConceptTree) -> bool:
    return _says(_EVENT_OPENED_PARKED_DAMAGE_RX, tree.residues())


def _event_opened_parked_damage_unlinked(tree: ConceptTree) -> bool:
    return _event_opened_parked_damage(tree) and _no_removal_link(tree)


# Nine burns to any target phase v0.133.0 parks with an amount it cannot bind (a
# power, a count, an X "where X is ..."): the leave walk reads a parked damage
# only where its clause states a fixed amount (``deaths._recovered_amount``, over
# ``clause_grammar.stated_damage``) and holds the rest rather than read them as a
# kill of any creature. Ian the Reckless ("deal damage equal to its power to you
# and any target"), Morgue Burst, Rumbling Aftershocks, Sentinel Tower and
# Voracious Dragon park the damage clause; Mount Velus Manticore, Niv-Mizzet,
# Guildpact, Porcuparrot and Zenith Flare park the "where X is ..." their damage
# deals. The read is of the clause the recovery stage reads as damage
# (``recovered_by`` "damage"), so the same "where X" parked on another verb is
# none of these (Archipelagore's tap, Insatiable Hemophage's life loss).
_COUNTED_PARKED_DAMAGE_RX = re.compile(
    r"^(?:deal damage equal to its power to you and any target"
    r"|deal damage to any target equal to the power of the card returned this way"
    r"|deal damage to any target equal to the number of times that spell was kicked"
    r"|deal damage to any target equal to 1 plus the number of instant and sorcery "
    r"spells cast before that spell"
    r"|deal damage to any target equal to twice the number of goblins it devoured"
    r"|where X is the number of card types the discarded card has"
    r"|where X is the number of different color pairs among permanents you control "
    r"that are exactly two colors"
    r"|where X is the number of times ~ has mutated"
    r"|where X is the number of cards with a cycling ability in your graveyard)$",
    re.IGNORECASE,
)


def _counted_parked_damage(tree: ConceptTree) -> bool:
    return any(
        c.recovered_by == "damage" and _COUNTED_PARKED_DAMAGE_RX.search(c.raw or "")
        for c in tree.iter_concepts()
    )


def _counted_parked_damage_unlinked(tree: ConceptTree) -> bool:
    return _counted_parked_damage(tree) and _no_removal_link(tree)


# A parked damage to a target creature that also reaches other creatures, which
# the leave walk reads as one sweep (reach ``all``, untargeted) and no
# single-target link: Brightflame's "deal X damage to target creature and each
# other creature that shares a color with it" (the target and a sweep of those
# sharing a color; an X amount, so no targeted half). Combo Attack's "Two target
# creatures your team controls each deal damage equal to their power to target
# creature" left the row: its "each" spreads the damage over its two targets and
# names no mass object (``recovery._each_over_targets_dropped``), so its link is
# the targeted one.
_TARGET_AND_MASS_DAMAGE_RX = re.compile(
    r"^deal X damage to target creature and each other creature that shares a "
    r"color with it$",
    re.IGNORECASE,
)


def _target_and_mass_damage(tree: ConceptTree) -> bool:
    return _says(_TARGET_AND_MASS_DAMAGE_RX, tree.residues())


def _target_and_mass_damage_unlinked(tree: ConceptTree) -> bool:
    return _target_and_mass_damage(tree) and _no_removal_link(tree)


# Shackles of Treachery: "Until end of turn, it gains haste and 'Whenever this
# creature deals damage, destroy target Equipment attached to it.'" Phase parks
# the granted trigger's destroy ("destroy target Equipment attached to it"); the
# leave walk reads no parked clause inside a granted body.
_GRANTED_PARKED_DESTROY_RX = re.compile(
    r"^destroy target equipment attached to it$", re.IGNORECASE
)


def _granted_parked_destroy(tree: ConceptTree) -> bool:
    return _says(_GRANTED_PARKED_DESTROY_RX, tree.residues())


def _granted_parked_destroy_unlinked(tree: ConceptTree) -> bool:
    return _granted_parked_destroy(tree) and _no_removal_link(tree)


# Callidus Assassin's "except it has 'When this creature enters, destroy up to one
# other target creature with the same name as this creature'" and Evil Twin's
# "except it has '{U}{B}, {T}: Destroy target creature with the same name as this
# creature'": phase types the destroy in the copy's added ability, which the leave
# walk does not read (a copy's ``except`` abilities).
_COPY_SAME_NAME_DESTROY_RX = re.compile(
    r"\bdestroy (?:up to one other )?target creature with the same name as this "
    r"creature\b",
    re.IGNORECASE,
)

# Grim Contest: "Choose target creature you control and target creature an
# opponent controls. Each of those creatures deals damage equal to its toughness
# to the other." Phase types an ``EachSourceDealsDamage`` whose recipient is the
# other of its two sources (``OtherBatchSource``), which the leave walk reads as
# no permanent.
_TOUGHNESS_EXCHANGE_RX = re.compile(
    r"\beach of those creatures deals damage equal to its toughness to the other\b",
    re.IGNORECASE,
)

# Mega Flare: "For each opponent, choose up to one target creature that player
# controls. Mega Flare deals damage equal to the greatest power among creatures you
# control to each of the chosen creatures." Phase v0.133.0 writes a ``DamageAll``
# of a ``Typed`` with no type and no choice before it: the chosen creatures are
# lost, so the damage names no permanent.
_PER_OPPONENT_TARGET_DAMAGE_RX = re.compile(
    r"\bfor each opponent, choose up to one target creature that player controls\. "
    r"[^.]+ deals damage equal to the greatest power among creatures you control to "
    r"each of the chosen creatures\b",
    re.IGNORECASE,
)

# Sonar Strike: "Sonar Strike deals 4 damage to target attacking, blocking, or
# tapped creature." Phase v0.133.0 writes the target as a ``Typed`` naming no type
# and no property: the creature is lost, so the damage names no permanent.
_COMBAT_STATE_TARGET_DAMAGE_RX = re.compile(
    r"\bdeals \d+ damage to target attacking, blocking, or tapped creature\b",
    re.IGNORECASE,
)

# Injury (Insult // Injury's Aftermath face): "Injury deals 2 damage to target
# creature and 2 damage to target player or planeswalker." Phase gives the face no
# unit (the W2c gap ``insult_injury_aftermath_face_unparsed`` names).
# Tetsuo, Imperial Champion's attack trigger, gated "if it's equipped", parks its
# first mode's "deals damage ... to any target" (the gate the parked condition,
# as the row's other keys read it: Awaken the Sleeper's "If it's equipped, you
# may destroy all Equipment" is no such residue).


def _tetsuo_removal_gap(tree: ConceptTree) -> bool:
    return _tetsuo_gap(tree) and _no_removal_link(tree)


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="self_or_creature_exile_creature_arm_dropped",
                key="blink_flicker",
                subject="enabler",
                kind="upstream_parse_failure",
                todo=_upstream(
                    "Kaya, Ghost Assassin's 'Exile Kaya or up to one target "
                    "creature' is typed as an exile of the card alone, the "
                    "creature arm and its target dropped. Retires on the bump "
                    "that types the creature arm (the leave link then reads it)"
                ),
                census=(
                    "1 hit / every card the bulk holds (Kaya, Ghost Assassin), "
                    f"{_BLINK_KEYS_CENSUS}"
                ),
                pins=("Kaya, Ghost Assassin",),
                gap=_no_blink_maker_link,
                match=_oracle_match(_SELF_OR_CREATURE_EXILE_RX),
            ),
            Bridge(
                bridge_id="flip_gated_granted_blink_unread",
                key="blink_flicker",
                subject="enabler",
                kind="grammar_straggler",
                todo=(
                    "the links' frontier (ADR-0070): the shared effect walk drops "
                    "a coin flip's outcomes as the card's own drawback "
                    "(reads.is_own_drawback), so Frenetic Sliver's granted 'If you "
                    "win the flip, exile this permanent and return it' makes no "
                    "link; retires when the walk keeps a self-exile the same "
                    "outcome returns"
                ),
                census=(
                    "1 hit / every card the bulk holds (Frenetic Sliver), "
                    f"{_BLINK_KEYS_CENSUS}"
                ),
                pins=("Frenetic Sliver",),
                gap=_no_blink_maker_link,
                match=_oracle_match(_FLIP_GATED_GRANTED_BLINK_RX),
            ),
            Bridge(
                bridge_id="replacement_blink_unread",
                key="blink_flicker",
                subject="enabler",
                kind="grammar_straggler",
                todo=(
                    "the links' frontier (ADR-0070): no link shape holds a "
                    "replacement that changes where a leaving permanent goes (CR "
                    "614.1a: Cosmic Intervention's 'exile it instead. Return it to "
                    "the battlefield'), and phase writes the replaced permanent's "
                    "exile as one of the card itself; retires when the leave walk "
                    "reads such a replacement over your permanents"
                ),
                census=(
                    "1 hit / every card the bulk holds (Cosmic Intervention), "
                    f"{_BLINK_KEYS_CENSUS}"
                ),
                pins=("Cosmic Intervention",),
                gap=_no_blink_maker_link,
                match=_oracle_match(_REPLACEMENT_BLINK_RX),
            ),
            Bridge(
                bridge_id="combat_damage_blink_unread",
                key="blink_flicker",
                subject="enabler",
                kind="grammar_straggler",
                todo=(
                    "the links' frontier (ADR-0070): a trigger's own object is read "
                    "only on the events deaths._EVENTS_ON_THE_BATTLEFIELD names, and "
                    "'Whenever a creature you control deals combat damage to a "
                    "player' is not among them; retires when the links read that "
                    "event's object (Gossip's Talent's exiled and returned creature)"
                ),
                census=(
                    "1 hit / every card the bulk holds (Gossip's Talent), "
                    f"{_BLINK_KEYS_CENSUS}"
                ),
                pins=("Gossip's Talent",),
                gap=_no_blink_maker_link,
                match=_oracle_match(_COMBAT_DAMAGE_BLINK_RX),
            ),
        )
    }
)


# ``self_blink|you|`` is emitted on the leave links in ``links.labels.blinks_itself``.
# A card that blinks only itself, whose blink the links do not read, keeps the key by
# one of these rows (the coordinator's G130 (1): the owner's blink boundary (1) keeps
# such a card its self-blink key and its place on the entering and leaves pages),
# gap-gated on the card having no link in the view. None of them is a maker.


def _no_self_blink_link(tree: ConceptTree) -> bool:
    """No leave link of the card is in the ``self_blink`` key's view
    (``links.labels.blinks_itself``, read per tree as the card reads it)."""
    # Imported here, as in ``_no_view_link``: the lanes package is initializing.
    from mtg_utils._analysis.links.labels import blink_key_view_links

    return not blink_key_view_links(tree, "self_blink")


# Cosima, God of the Voyage: "At the beginning of your upkeep, you may exile Cosima. If
# you do, it gains "Whenever a land you control enters, if Cosima is exiled, you may put
# a voyage counter on it. If you don't, return Cosima to the battlefield ..."" The
# return sits in a trigger the exile grants the exiled card, which the leave walk does
# not read as the exile's own return (``reads.returns_what_it_took``).
_GRANTED_RETURN_SELF_BLINK_RX = re.compile(
    r"\bat the beginning of your upkeep, you may exile [^.]+\. if you do, it gains "
    r".whenever a land you control enters, if [^.]+ is exiled, you may put a voyage "
    r"counter on it\. if you don't, return [^.]+ to the battlefield\b",
    re.IGNORECASE,
)

# Lae'zel, Githyanki Warrior: "When you cast this spell, it gains "When this creature
# becomes the target of a spell or ability an opponent controls, you may exile this
# creature, then return it to the battlefield under its owner's control."" The
# self-blink is a trigger the card's cast grants it, which the leave walk does not read
# as an ability of the permanent.
_CAST_GRANTED_SELF_BLINK_RX = re.compile(
    r"\bwhen you cast this spell, it gains .when this creature becomes the target "
    r"of a spell or ability an opponent controls, you may exile this creature, then "
    r"return it to the battlefield under its owner's control\b",
    re.IGNORECASE,
)

# Meandering Towershell: "Whenever this creature attacks, exile it. Return it to the
# battlefield under your control tapped and attacking at the beginning of the declare
# attackers step on your next turn." The links read a trigger's own object only on the
# events deaths._EVENTS_ON_THE_BATTLEFIELD names; attacking is not one of them.
_ATTACK_SELF_BLINK_RX = re.compile(
    r"\bwhenever this creature attacks, exile it\. return it to the battlefield under "
    r"your control tapped and attacking\b",
    re.IGNORECASE,
)


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="granted_return_self_blink_unread",
                key="self_blink",
                kind="grammar_straggler",
                todo=(
                    "the links' frontier (ADR-0070): Cosima, God of the Voyage's "
                    "return is in a trigger the upkeep exile grants the exiled card; "
                    "retires when the leave walk reads a return a granted trigger of "
                    "the exiled card makes as the exile's own"
                ),
                census=(
                    "1 hit / every card the bulk holds (Cosima, God of the Voyage), "
                    f"{_BLINK_KEYS_CENSUS}"
                ),
                pins=("Cosima, God of the Voyage // The Omenkeel",),
                gap=_no_self_blink_link,
                match=_oracle_match(_GRANTED_RETURN_SELF_BLINK_RX),
            ),
            Bridge(
                bridge_id="cast_granted_self_blink_unread",
                key="self_blink",
                kind="grammar_straggler",
                todo=(
                    "the links' frontier (ADR-0070): Lae'zel, Githyanki Warrior's "
                    "self-blink is a trigger its own cast grants it; retires when the "
                    "leave walk reads a trigger a cast trigger grants the permanent"
                ),
                census=(
                    "1 hit / every card the bulk holds (Lae'zel, Githyanki Warrior), "
                    f"{_BLINK_KEYS_CENSUS}"
                ),
                pins=("Lae'zel, Githyanki Warrior",),
                gap=_no_self_blink_link,
                match=_oracle_match(_CAST_GRANTED_SELF_BLINK_RX),
            ),
            Bridge(
                bridge_id="attack_self_blink_unread",
                key="self_blink",
                kind="grammar_straggler",
                todo=(
                    "the links' frontier (ADR-0070): a trigger's own object is read "
                    "only on the events deaths._EVENTS_ON_THE_BATTLEFIELD names, and "
                    "an attack is not among them (Meandering Towershell's 'Whenever "
                    "this creature attacks, exile it. Return it'); retires with the "
                    "combat-event object read the backlog holds"
                ),
                census=(
                    "1 hit / every card the bulk holds (Meandering Towershell), "
                    f"{_BLINK_KEYS_CENSUS}"
                ),
                pins=("Meandering Towershell",),
                gap=_no_self_blink_link,
                match=_oracle_match(_ATTACK_SELF_BLINK_RX),
            ),
            *_removal_rows(
                Bridge(
                    bridge_id="event_opened_parked_destroy_held",
                    key="removal",
                    kind="upstream_parse_failure",
                    todo=_upstream(
                        "Argentum Masticore's reflexive 'When you discard a card "
                        "this way, destroy target nonland permanent ...', parked. "
                        "Retires on the bump that types the trigger, or once the "
                        "leave walk reads such an event (``deaths._recovered_held``)"
                    ),
                    census=(
                        "1 hit / every card the bulk holds (Argentum Masticore), "
                        f"{_REMOVAL_KEYS_CENSUS}"
                    ),
                    pins=("Argentum Masticore",),
                    gap=_event_opened_parked_destroy_unlinked,
                    match=_event_opened_parked_destroy,
                )
            ),
            *_removal_rows(
                Bridge(
                    bridge_id="event_opened_parked_damage_held",
                    key="removal",
                    kind="upstream_parse_failure",
                    todo=_upstream(
                        "three burns parked in a clause opening on an event of its "
                        "own (a reflexive discard, a reveal, counters removed): "
                        "Chomping Mastasaur, Keranos, God of Storms, Magma "
                        "Pummeler. Retires card by card on the bump that types each "
                        "trigger, or once the leave walk reads such an event "
                        "(``deaths._recovered_held``)"
                    ),
                    census=(
                        "3 hits / every card the bulk holds, one a clause (Chomping "
                        "Mastasaur, Keranos, God of Storms, Magma Pummeler), "
                        f"{_REMOVAL_KEYS_CENSUS}"
                    ),
                    pins=(
                        "Chomping Mastasaur",
                        "Keranos, God of Storms",
                        "Magma Pummeler",
                    ),
                    gap=_event_opened_parked_damage_unlinked,
                    match=_event_opened_parked_damage,
                ),
            ),
            *_removal_rows(
                Bridge(
                    bridge_id="counted_parked_damage_held",
                    key="removal",
                    kind="upstream_parse_failure",
                    todo=_upstream(
                        "nine burns to any target parked with an amount phase cannot "
                        "bind (a power, a count, an X). Retires card by card on the "
                        "bump that types each amount, or once the leave walk reads a "
                        "parked damage of a counted amount (``deaths."
                        "_recovered_amount``)"
                    ),
                    census=(
                        "9 hits / every card the bulk holds, one a clause (Ian the "
                        "Reckless, Morgue Burst, Mount Velus Manticore, Niv-Mizzet, "
                        "Guildpact, Porcuparrot, Rumbling Aftershocks, Sentinel "
                        "Tower, Voracious Dragon, Zenith Flare), "
                        f"{_REMOVAL_KEYS_CENSUS}"
                    ),
                    pins=(
                        "Ian the Reckless",
                        "Morgue Burst",
                        "Mount Velus Manticore",
                        "Niv-Mizzet, Guildpact",
                        "Porcuparrot",
                        "Rumbling Aftershocks",
                        "Sentinel Tower",
                        "Voracious Dragon",
                        "Zenith Flare",
                    ),
                    gap=_counted_parked_damage_unlinked,
                    match=_counted_parked_damage,
                ),
            ),
            *_removal_rows(
                Bridge(
                    bridge_id="target_and_mass_damage_read_as_sweep",
                    key="removal",
                    kind="upstream_parse_failure",
                    todo=_upstream(
                        "a parked damage to a target creature that also reaches "
                        "other creatures (Brightflame), which the leave walk reads "
                        "as one untargeted sweep. Retires on the bump that types "
                        "it, or once the leave walk reads the targeted half of a "
                        "parked 'target and each' damage of an X amount"
                    ),
                    census=(
                        "1 hit / every card the bulk holds (Brightflame), "
                        f"{_REMOVAL_KEYS_CENSUS}"
                    ),
                    pins=("Brightflame",),
                    gap=_target_and_mass_damage_unlinked,
                    match=_target_and_mass_damage,
                ),
            ),
            *_removal_rows(
                Bridge(
                    bridge_id="granted_parked_destroy_unread",
                    key="removal",
                    kind="upstream_parse_failure",
                    todo=_upstream(
                        "Shackles of Treachery's granted 'destroy target Equipment "
                        "attached to it', parked. Retires on the bump that types it, "
                        "or once the leave walk reads a parked clause inside a "
                        "granted body"
                    ),
                    census=(
                        "1 hit / every card the bulk holds (Shackles of Treachery), "
                        f"{_REMOVAL_KEYS_CENSUS}"
                    ),
                    pins=("Shackles of Treachery",),
                    gap=_granted_parked_destroy_unlinked,
                    match=_granted_parked_destroy,
                )
            ),
            *_removal_rows(
                Bridge(
                    bridge_id="copy_same_name_destroy_unread",
                    key="removal",
                    kind="grammar_straggler",
                    todo=(
                        "the links' frontier (ADR-0070): a destroy in the ability a "
                        "copy adds ('except it has ...': Callidus Assassin, Evil "
                        "Twin) has no leave link; retires when the leave walk reads a "
                        "copy's added abilities"
                    ),
                    census=(
                        "2 hits / every card the bulk holds (Callidus Assassin, Evil "
                        f"Twin), {_REMOVAL_KEYS_CENSUS}"
                    ),
                    pins=("Callidus Assassin", "Evil Twin"),
                    gap=_no_removal_link,
                    match=_oracle_match(_COPY_SAME_NAME_DESTROY_RX),
                )
            ),
            *_removal_rows(
                Bridge(
                    bridge_id="toughness_exchange_damage_unread",
                    key="removal",
                    kind="grammar_straggler",
                    todo=(
                        "the links' frontier (ADR-0070): Grim Contest's "
                        "EachSourceDealsDamage to the other of its two sources "
                        "(OtherBatchSource) names no permanent to the leave walk; "
                        "retires when it reads that recipient as the other target"
                    ),
                    census=(
                        "2 hits / every card the bulk holds (Grim Contest; The "
                        "Great Aerie, a plane legal nowhere), "
                        f"{_REMOVAL_KEYS_CENSUS}"
                    ),
                    pins=("Grim Contest",),
                    gap=_no_removal_link,
                    match=_oracle_match(_TOUGHNESS_EXCHANGE_RX),
                ),
            ),
            *_removal_rows(
                Bridge(
                    bridge_id="per_opponent_target_damage_dropped",
                    key="removal",
                    kind="upstream_parse_failure",
                    todo=_upstream(
                        "Mega Flare's per-opponent targets are written as a "
                        "DamageAll of a Typed with no type and no choice before it. "
                        "Retires on the bump that types the chosen creatures"
                    ),
                    census=(
                        "1 hit / every card the bulk holds (Mega Flare), "
                        f"{_REMOVAL_KEYS_CENSUS}"
                    ),
                    pins=("Mega Flare",),
                    gap=_no_removal_link,
                    match=_oracle_match(_PER_OPPONENT_TARGET_DAMAGE_RX),
                ),
            ),
            *_removal_rows(
                Bridge(
                    bridge_id="combat_state_target_damage_dropped",
                    key="removal",
                    kind="upstream_parse_failure",
                    todo=_upstream(
                        "Sonar Strike's 'target attacking, blocking, or tapped "
                        "creature' is written as a Typed naming no type and no "
                        "property. Retires on the bump that types the target"
                    ),
                    census=(
                        "1 hit / every card the bulk holds (Sonar Strike), "
                        f"{_REMOVAL_KEYS_CENSUS}"
                    ),
                    pins=("Sonar Strike",),
                    gap=_no_removal_link,
                    match=_oracle_match(_COMBAT_STATE_TARGET_DAMAGE_RX),
                ),
            ),
            *_removal_rows(
                Bridge(
                    bridge_id="insult_injury_aftermath_face_removal",
                    key="removal",
                    kind="missing_face",
                    todo=(
                        "the same W2c / phase gap as insult_injury_aftermath_face_"
                        "unparsed: Injury's 'deals 2 damage to target creature' has "
                        "no unit. Retires when either path gives the face a unit"
                    ),
                    census=(
                        "1 hit / 32,046 commander-legal (Insult // Injury), MTGJSON "
                        "2026-10-17 @ phase v0.104.0"
                    ),
                    pins=("Insult // Injury",),
                    gap=_no_removal_link,
                    match=_insult_injury_match,
                ),
            ),
            *_removal_rows(
                _residue_row(
                    "tetsuo_equipped_condition_removal_parked",
                    "removal",
                    "unparsed_condition",
                    "the 'if it's equipped' gate on a modal attack trigger whose "
                    "first mode burns any target",
                    ("Tetsuo, Imperial Champion",),
                    _tetsuo_removal_gap,
                    _oracle_match(_TETSUO_RX),
                    hits=1,
                ),
            ),
        )
    }
)


# ── The crimes page reads targeting (ADR-0070, "the crimes page reads targeting,
# by the rule") ────────────────────────────────────────────────────────────────
# A card commits a crime by its removal where a removal link's permanent is a
# target or its ability targets a player who can be an opponent (CR 700.13;
# ``links.labels.commits_a_crime``): the ``crime_makers`` lane emits on those
# links. The removal-family rows above carry a ``crime_makers`` twin where each of
# their cards' text targets (:func:`_with_crime_twin`); a card whose text targets
# and whose links carry neither fact (the coordinator's G134 (2), and the players
# ``targets_player`` misses) keeps the key by one of these rows, gap-gated on the
# card having no crime link.
_CRIMES_CENSUS = "MTGJSON + phase v0.133.0 card-data, 2026-12-14"


def _no_crime_link(tree: ConceptTree) -> bool:
    """No leave link of the card is in ``links.labels.commits_a_crime``."""
    # Imported here: ``links.deaths`` imports ``lanes._shared``, which the lanes
    # package (and so this module's import chain) is still initializing.
    from mtg_utils._analysis.links.labels import crime_links

    return not crime_links(tree)


# Eight removals aimed by a target whose leave link carries no target fact: a
# clause phase v0.133.0 parks and the recovery stage reads with none (verb
# ``Unimplemented``), or a player target the link does not carry
# (``targets_player``): Dead Ringers ("Destroy two target nonblack
# creatures unless either one is a color the other isn't"), Friendly Fire
# ("Target creature's controller reveals a card at random from their hand. ...
# deals damage to that creature and that player"), Impact Resonance ("X damage
# divided as you choose among any number of target creatures"), Arcum's Whistle
# ("Choose target non-Wall creature the active player has controlled ... destroy
# it if it didn't attack this turn"), Lavalanche ("X damage to target player or
# planeswalker and each creature that player ... controls", as Bonfire of the
# Damned and Heart of Bogardan say too) and Do or Die
# ("Separate all creatures target player controls into two piles. Destroy all
# creatures in the pile of that player's choice").
_PARKED_TARGET_REMOVAL_RX = re.compile(
    r"\b(?:destroy two target nonblack creatures unless either one is a color the "
    r"other isn't"
    r"|target creature's controller reveals a card at random from their hand\. "
    r"[^.]+ deals damage to that creature and that player"
    r"|deals x damage divided as you choose among any number of target creatures, "
    r"where x is the greatest amount of damage dealt by a source"
    r"|choose target non-wall creature the active player has controlled "
    r"continuously since the beginning of the turn\b[^\n]*\bdestroy it if it "
    r"didn't attack this turn"
    r"|deals x damage to target player or planeswalker and each creature that "
    r"player or that planeswalker's controller controls"
    r"|separate all creatures target player controls into two piles\. destroy all "
    r"creatures in the pile of that player's choice)\b",
    re.IGNORECASE,
)

# Two removals of an earlier target that the leave walk reads as an untargeted
# "it" or "that creature": Inquisitor's Snare ("Prevent all damage target
# attacking or blocking creature would deal this turn. If that creature is black
# or red, destroy it") and Alpha Brawl ("Target creature an opponent controls
# deals damage equal to its power to each other creature that player controls,
# then each of those creatures deals damage equal to its power to that
# creature").
_TARGET_BACK_REFERENCE_REMOVAL_RX = re.compile(
    r"\b(?:prevent all damage target attacking or blocking creature would deal "
    r"this turn\. if that creature is black or red, destroy it"
    r"|target creature an opponent controls deals damage equal to its power to "
    r"each other creature that player controls, then each of those creatures "
    r"deals damage equal to its power to that creature)\b",
    re.IGNORECASE,
)

# Two punishers whose opponent is a target: Braids's Frightful Return's chapter
# III ("Target opponent may sacrifice a nonland, nontoken permanent of their
# choice") and Rakdos, Patron of Chaos ("target opponent may sacrifice two
# nonland, nontoken permanents of their choice"). Phase v0.133.0 writes each with
# the wrapper's ``player_scope: Opponent`` and no ``TargetOnly``, so the
# punisher's link carries no ``targets_player``.
_TARGET_OPPONENT_PUNISHER_RX = re.compile(
    r"\b(?:iii — target opponent may sacrifice a nonland, nontoken permanent of "
    r"their choice"
    r"|target opponent may sacrifice two nonland, nontoken permanents of their "
    r"choice)\b",
    re.IGNORECASE,
)


BRIDGES.update(
    {
        b.bridge_id: b
        for b in (
            Bridge(
                bridge_id="crime_parked_target_removal_unread",
                key=signal_keys.CRIME_MAKERS,
                kind="grammar_straggler",
                todo=(
                    "the links' frontier (ADR-0070): eight removals aimed by a "
                    "target whose recovered or typed link carries neither "
                    "``targeted`` nor ``targets_player`` (Dead Ringers, Friendly "
                    "Fire, Impact Resonance, Arcum's Whistle, Lavalanche, Bonfire of "
                    "the Damned, Heart of Bogardan, Do or Die); retires "
                    "card by card once the leave walk carries the target fact of "
                    "such a clause"
                ),
                census=(
                    "8 hits / every card the bulk holds (Dead Ringers, Friendly "
                    "Fire, Impact Resonance, Arcum's Whistle, Lavalanche, Bonfire "
                    "of the Damned, Heart of Bogardan, Do or Die; the last four "
                    f"by their player target), {_CRIMES_CENSUS}"
                ),
                pins=(
                    "Dead Ringers",
                    "Friendly Fire",
                    "Impact Resonance",
                    "Arcum's Whistle",
                    "Lavalanche",
                    "Do or Die",
                ),
                gap=_no_crime_link,
                match=_oracle_match(_PARKED_TARGET_REMOVAL_RX),
            ),
            Bridge(
                bridge_id="crime_target_back_reference_unread",
                key=signal_keys.CRIME_MAKERS,
                kind="grammar_straggler",
                todo=(
                    "the links' frontier (ADR-0070): a typed destroy or damage of an "
                    "'it' or 'that creature' after an earlier target carries no "
                    "``targeted`` (Inquisitor's Snare, Alpha Brawl); retires when "
                    "the leave walk reads such a back reference as the target"
                ),
                census=(
                    "2 hits / every card the bulk holds (Inquisitor's Snare, Alpha "
                    f"Brawl), {_CRIMES_CENSUS}"
                ),
                pins=("Inquisitor's Snare", "Alpha Brawl"),
                gap=_no_crime_link,
                match=_oracle_match(_TARGET_BACK_REFERENCE_REMOVAL_RX),
            ),
            Bridge(
                bridge_id="crime_target_opponent_dropped",
                key=signal_keys.CRIME_MAKERS,
                kind="upstream_parse_failure",
                todo=_upstream(
                    "two punishers whose 'target opponent may sacrifice' is written "
                    "with the wrapper's player_scope Opponent and no TargetOnly "
                    "(Braids's Frightful Return's chapter III; Rakdos, Patron of "
                    "Chaos). Retires on the bump that types the targeted opponent "
                    "(the link then carries ``targets_player``)"
                ),
                census=(
                    "2 hits / every card the bulk holds (Braids's Frightful Return, "
                    f"Rakdos, Patron of Chaos), {_CRIMES_CENSUS}"
                ),
                pins=("Braids's Frightful Return", "Rakdos, Patron of Chaos"),
                gap=_no_crime_link,
                match=_oracle_match(_TARGET_OPPONENT_PUNISHER_RX),
            ),
        )
    }
)


def bridge_fires(bridge_id: str, tree: ConceptTree) -> bool:
    """Whether the registered bridge fires for this tree (gap AND match)."""
    return BRIDGES[bridge_id].fires(tree)


@cache
def bridges_for(key: str) -> tuple[Bridge, ...]:
    """Every ledgered bridge serving signal ``key`` — the question the ledger
    exists to answer (ADR-0048), so retirement and review read one place."""
    return tuple(b for b in BRIDGES.values() if b.key == key)


def bridge_signals(tree: ConceptTree) -> list[Signal]:
    """The one lane every ledgered bridge fires through (ADR-0048): each row that
    fires for ``tree`` emits its own ``Signal`` (key + scope from the row). No lane
    names a bridge id; the crosswalk's per-lane dedupe by (key, scope, subject)
    folds a bridge's signal into a structural read of the same ident."""
    return [b.signal(tree) for b in BRIDGES.values() if b.fires(tree)]
