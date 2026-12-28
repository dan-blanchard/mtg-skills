"""The corrected concept trees a card resolves to — ONE owner of the pipeline
(ADR-0047; the substrate of ADR-0035 / ADR-0038).

A card's ``oracle_id`` resolves to one :class:`ConceptTree` per phase face record —
strict-loaded against the committed mirror schema, overlaid into the concept
vocabulary (with the ADR-0038 recovery stage at the overlay's tail), then run
through the named overlay-correction stage — plus the predefined-token trees the
card creates whose ability text phase left blank, plus (when the bulk record is
threaded) one text-only tree per bulk face phase has no record for (ADR-0038 W2c).
That composition happens HERE and nowhere else: :func:`face_tree` is the per-record
core, :func:`build_trees` the pure per-oid product, :func:`trees_for` the memoized
production resolver, :func:`seed_trees` the testkit's CI-safe warm.

Two products (ADR-0047): this module's **corrected trees** are what every structural
reader gets — the compat ``Card`` builder, the tuner's commander-cost and grant reads,
the rate metric, ident provenance, the limiter discounts, the removal-answer walk.
The **signal trees** (corrected + the signals-only tree-synthesis stage) are layered
on by ``_analysis.signal_trees`` for the lanes and the theme presets. No reader
re-applies a stage.

A DFC / split card shares one ``oracle_id`` across its faces, and phase emits one
``card-data.json`` record per face; each face is a separate tree — NEVER merged into
one (a merged tree would corrupt card-level reads like ``is_type`` / cmc that only
make sense per-face). Readers union per-tree results. An empty tuple covers no
oracle_id, no phase record / schema, and every face drifting from the committed
schema — each degrading the reader to "nothing structured", never to text-guessing
(post-``PHASE_TAG`` new-set cards land here after a routine ``download-mtgjson``
refresh and must yield no signals, not partial text-derived ones).
"""

from __future__ import annotations

import functools
import json
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING

from mtg_utils._card_ir.paid_costs import HIDDEN, settled, split_id

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Sequence

    from mtg_utils._card_ir.crosswalk import ConceptTree
    from mtg_utils._card_ir.crosswalk.reads import FactsZone, ObjectFacts
    from mtg_utils._card_ir.mirror.schema import MirrorSchema
    from mtg_utils._card_ir.tree_store import TreeStore


class PhaseRecordIndex:
    """oracle_id → its phase records, each oracle_id's decoded from its own JSON
    on first read and kept: a tune reads a few thousand of the ~35,000, so the
    process never decodes the rest (:func:`_phase_record_index`)."""

    __slots__ = ("_blobs", "_decoded")

    def __init__(self, blobs: dict[str, bytes]) -> None:
        self._blobs = blobs
        self._decoded: dict[str, tuple[dict, ...]] = {}

    def get(
        self, oid: str, default: tuple[dict, ...] | None = None
    ) -> tuple[dict, ...] | None:
        recs = self._decoded.get(oid)
        if recs is None:
            blob = self._blobs.get(oid)
            if blob is None:
                return default
            recs = self._decoded[oid] = tuple(json.loads(blob))
        return recs

    def __len__(self) -> int:
        return len(self._blobs)

    def __contains__(self, oid: object) -> bool:
        return oid in self._blobs


def _records_sidecar_key() -> int:
    """What the records sidecar was grouped by: the content of the grouping code
    (``_card_ir.build.group_by_oracle_id``) and of ``_phase``, whose impostor
    records the grouping drops, and the phase tag — so an edit to either file
    rebuilds it, with no version to bump by hand."""
    import hashlib

    from mtg_utils import _phase
    from mtg_utils._card_ir import build

    hasher = hashlib.sha256(f"phase_tag:{_phase.PHASE_TAG}".encode())
    for module in (build, _phase):
        hasher.update(Path(module.__file__ or "").read_bytes())
    return int(hasher.hexdigest()[:15], 16)


def _records_sidecar_path(card_data: Path) -> Path:
    """Where the records sidecar for ``card_data`` lives: beside it."""
    return card_data.with_name(card_data.name + ".records.pkl")


class _StaleError(Exception):
    """The records sidecar is missing or stale (:func:`_record_blobs`)."""


def _record_blobs(card_data: Path) -> dict[str, bytes]:
    """oracle_id → the JSON of its grouped phase records, from the pickled
    sidecar beside ``card_data`` (:func:`_records_sidecar_path`). Read first;
    only a sidecar missing, older than card-data or keyed by other code
    (:func:`_records_sidecar_key`) is rebuilt, under a lock, re-read inside it
    so concurrent first runs build it once (``_sidecar.exclusive_lock``)."""
    from mtg_utils._sidecar import exclusive_lock, load_pickle_sidecar

    sidecar = _records_sidecar_path(card_data)
    key = _records_sidecar_key()

    def load(build_fn: Callable[[], dict[str, bytes]]) -> dict[str, bytes]:
        return load_pickle_sidecar(
            card_data,
            sidecar,
            version_tag=key,
            value_key="records",
            build_fn=build_fn,
            validate=lambda v: isinstance(v, dict),
        )

    def stale() -> dict[str, bytes]:
        raise _StaleError

    try:
        return load(stale)
    except _StaleError:
        with exclusive_lock(sidecar.with_name(sidecar.name + ".lock")):
            return load(lambda: _group_blobs(card_data))


def _group_blobs(card_data: Path) -> dict[str, bytes]:
    """``card_data``'s records grouped by oracle_id
    (``_card_ir.build.group_by_oracle_id``), each group as its own JSON."""
    from mtg_utils import _gc
    from mtg_utils._card_ir.build import group_by_oracle_id

    # Decoding the ~100 MB file allocates millions of containers, which trip
    # full collections that each walk the whole heap (the bulk pool included);
    # JSON builds no reference cycles, so nothing collectable waits while the
    # collector is paused.
    with _gc.paused():
        groups = group_by_oracle_id(json.loads(card_data.read_bytes()))
        return {oid: json.dumps(recs).encode() for oid, recs in groups.items()}


@functools.cache
def _phase_record_index() -> PhaseRecordIndex | None:
    """oracle_id → ALL phase ``card-data.json`` records sharing it (insertion
    order, so a DFC's front face precedes its back face), loaded once per
    process. ``None`` when phase card-data is unavailable so :func:`trees_for`
    degrades. Reuses :func:`~mtg_utils._card_ir.build.group_by_oracle_id` — the
    same grouping the sidecar builders use — so a DFC / split card's faces are
    never silently dropped here (ADR-0035/0038 task #74; a first-record-wins
    index previously dropped whichever face iterated second, e.g. Avatar
    Aang's front face when phase's dict keys sort its back face first).

    The groups are read from a sidecar beside card-data holding each
    oracle_id's records as its own JSON (:func:`_record_blobs`), decoded only
    when read (:class:`PhaseRecordIndex`): decoding the whole file cost every
    process about 0.6 s of a tune, most of it for cards the tune never reads.
    A decoded group is the file's own records, value for value."""
    from mtg_utils import _phase

    try:
        blobs = _record_blobs(_phase.ensure_card_data())
    except (FileNotFoundError, RuntimeError, OSError, ValueError):
        return None
    return PhaseRecordIndex(blobs) if blobs else None


@functools.cache
def _committed_schema() -> MirrorSchema | None:
    """The committed phase-mirror schema (CI-usable fixture), loaded once per
    process. ``None`` when the fixture is missing."""
    from mtg_utils._card_ir.mirror.build import load_committed_schema

    try:
        return load_committed_schema()
    except (FileNotFoundError, ValueError):
        return None


# oracle_id → the tuple of per-face ConceptTrees (empty when unresolvable).
# Built lazily on first request per card so a tune never strict-loads
# the whole corpus up front (the Stage-4 overlay cache supersedes this).
# Cleared alongside the memoized indexes in tests.
_TREES_MEMO: dict[str, tuple[ConceptTree, ...]] = {}
# ADR-0025 folded-object fallback trees (text-only synthesis for wholly
# phase-uncovered objects) — a SEPARATE memo so the fold path and the plain
# path can't poison each other regardless of call order (2026-07-25 review).
_TEXT_ONLY_FALLBACK_MEMO: dict[str, tuple[ConceptTree, ...]] = {}
# oracle_id -> its trees read with its bulk faces, for a card whose bulk faces add
# a text-only tree (:func:`reads_bulk_faces`) — a memo of its own, so the plain
# read (``_TREES_MEMO``, the trees store) and the bulk-face read each answer the
# same whichever runs first.
_BULK_TREES_MEMO: dict[str, tuple[ConceptTree, ...]] = {}
# oracle_id -> :func:`reads_bulk_faces`'s answer.
_BULK_FACES_MEMO: dict[str, bool] = {}
# oracle_id -> the casefolded names of its phase face records (empty: it has none),
# as :func:`trees_for` read them off its records or its stored row.
_FACE_NAMES: dict[str, frozenset[str]] = {}


# memos of what a reader derived from these trees (:func:`derived_memo`)
_DERIVED_MEMOS: list[dict] = []


def derived_memo() -> dict:
    """A new memo of something read from a card's trees: emptied with them. Not
    ``signal_trees.derived_memo``, whose answers are read off the signal trees and go
    with its own ``clear_caches``; neither empties the other's."""
    memo: dict = {}
    _DERIVED_MEMOS.append(memo)
    return memo


def forget_derived() -> None:
    """Empty the memos of what was derived from the trees, and keep the trees."""
    for memo in _DERIVED_MEMOS:
        memo.clear()


def memos() -> tuple[dict, ...]:
    """Every memo of a card's trees and records, as :func:`clear_caches` empties them (a
    test that empties them puts them back: ``tests/conftest.py``, ``no_trees``)."""
    return (
        _TREES_MEMO,
        _TEXT_ONLY_FALLBACK_MEMO,
        _RECORDS_MEMO,
        _BULK_TREES_MEMO,
        _BULK_FACES_MEMO,
        _FACE_NAMES,
        *_DERIVED_MEMOS,
    )


def clear_caches() -> None:
    """Drop every memoized index / tree (test hygiene between fixture swaps).

    Defensive: a test may ``monkeypatch`` any of the memoized loaders with a plain
    lambda (no ``cache_clear``), so skip anything that is not an active cache."""
    for fn in (
        _phase_record_index,
        _committed_schema,
        _known_tokens_index,
        _tree_store,
    ):
        clear = getattr(fn, "cache_clear", None)
        if clear is not None:
            clear()
    for memo in memos():
        memo.clear()


# ── ADR-0038 W2c — text-only face trees ────────────────────────────────────
# phase emits NO ``card-data.json`` record at all for some multi-face halves
# (never even a drifted / Unimplemented one — a name lookup in phase's own
# corpus comes back empty). The refined census (casefolded bulk-face-name ↔
# phase-record-name join, over every bulk record whose oracle_id DOES have a
# phase group) found this is corpus-wide for the ``aftermath`` layout (96/96
# second halves — Failure // Comply's "Comply" face, etc.) plus exactly one
# two-face ``split`` gap ("Furious", off "Fast // Furious" — legal in
# commander/brawl/modern/legacy/vintage). adventure / transform / modal_dfc /
# flip / prepare are FULLY covered by phase (0 missing faces each); the
# original crude substring probe's larger numbers for those layouts were
# false positives from imprecise text matching, not real gaps.
#
# Defer-not-hack: three-/five-way "split" cards (Unglued/Unstable/Unfinity
# jokes like "Smelt // Herd // Saw", "Who // What // When // Where // Why")
# also miss faces by this join, but they are EXCLUDED — real tournament
# Magic never has more than two card faces on a split/aftermath/adventure/
# transform/modal_dfc card, so ``len(card_faces) != 2`` is a clean, principled
# gate (not a name/layout special-case) that drops every funny-set multi-way
# split while keeping the one legal two-face split gap. ``art_series`` /
# ``double_faced_token`` / ``reversible_card`` are excluded by layout name —
# none of them is a real two-face gameplay split (an art-card back, a token
# pair, two independent full prints sharing one physical card).

_TEXT_ONLY_EXCLUDED_LAYOUTS: frozenset[str] = frozenset(
    {
        "art_series",  # art-card backs, not a playable gameplay face
        "double_faced_token",  # token pairs, not a real card
        "reversible_card",  # two independent full prints, not a face-split
    }
)


def _face_key(name: str | None) -> str:
    """Casefold a face name to phase's join key (phase's own ``card-data.json``
    keys are lowercased face names; casefold is the Unicode-correct match)."""
    return (name or "").strip().casefold()


def fixed_stat(value: object) -> int | None:
    """A face's fixed printed power (or toughness) as an int, or ``None`` for a
    missing / non-fixed (``*``, ``1+*``) one — mirrors ``build_concept_tree``'s
    ``Fixed``-tag-only read of phase's own ``power`` node."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().lstrip("-").isdigit():
        return int(value.strip())
    return None


def _text_only_tree(face: dict, bulk: dict, *, oracle_id: str) -> ConceptTree | None:
    """One phase-missing face as a zero-unit text-only tree, or ``None`` for a
    blank oracle text (nothing to carry).

    ``units=()`` — no typed substrate exists for this face, so every
    unit-scoped structural lane (per-ability sibling co-occurrence, cost /
    static reads) sees an honest empty rather than a fabricated parse; every
    membership/gap gate that checks ``tree.units`` (or iterates it) degrades
    the same way it would for a vanilla card with no abilities. The
    whole-card ``oracle`` field carries the bulk text verbatim: the
    SANCTIONED byte-mirror lanes (b12) read it directly off ``tree.oracle``,
    and ``crosswalk_signals.extract_crosswalk_signals`` runs
    ``apply_overlay_corrections`` + ``apply_tree_synthesis`` over EVERY tree
    it is handed (not only phase-built ones) — so the ``tree_synthesis``
    bucket-B reference-only arms that key off ``tree.oracle`` (and the
    ADR-0038 clause-grammar recovery, which has nothing to re-decorate here
    since there are no ``other``-concept nodes) apply to a text-only tree
    exactly as they would to a phase-built one."""
    from mtg_utils._card_ir.crosswalk import ConceptTree, mana_value_of_cost
    from mtg_utils.type_line import CARD_TYPE_WORDS, split_type_line

    oracle = (face.get("oracle_text") or "").strip()
    if not oracle:
        return None
    type_words, sub_words = split_type_line(face.get("type_line") or "")
    # split_type_line lowercases; ConceptTree's card_types/supertypes/subtypes
    # are Title Case single words (phase's own convention — see
    # build_concept_tree). CARD_TYPE_WORDS classifies the em-dash-prefix
    # words into core types vs. supertypes (Legendary/Snow/Basic/…); every
    # word appearing on a split/aftermath/adventure/transform/modal_dfc face
    # in practice is one of the two (never Tribal/Plane/Scheme/…).
    card_types = tuple(w.capitalize() for w in type_words if w in CARD_TYPE_WORDS)
    card_supertypes = tuple(
        w.capitalize() for w in type_words if w not in CARD_TYPE_WORDS
    )
    card_subtypes = tuple(w.capitalize() for w in sub_words)
    cmc = mana_value_of_cost(face.get("mana_cost") or "")
    if cmc is None:
        cmc = int(bulk.get("cmc") or 0)
    return ConceptTree(
        name=face.get("name") or "",
        oracle_id=oracle_id,
        units=(),
        card_types=card_types,
        card_subtypes=card_subtypes,
        card_supertypes=card_supertypes,
        cmc=cmc,
        power=fixed_stat(face.get("power")),
        has_printed_cost=bool(face.get("mana_cost")),
        oracle=face.get("oracle_text") or "",
    )


def _face_names(recs: Sequence[dict]) -> frozenset[str]:
    """The casefolded names of an oracle_id's phase face records (:func:`_face_key`)."""
    return frozenset(_face_key(r.get("name")) for r in recs)


def _text_only_trees(
    bulk: dict, phase_names: frozenset[str], *, oracle_id: str
) -> list[ConceptTree]:
    """Text-only trees for every ``bulk`` face with no phase record of its name
    among ``phase_names`` (:func:`_face_names`) — scoped to real two-face gameplay
    layouts (see the module comment above the exclusion set).

    With NO phase records at all (a wholly phase-uncovered object — a folded
    dungeon or the Ring emblem, ADR-0025; reachable only through
    ``trees_for``'s empty-recs + bulk branch, never for a playable card), the
    two-face/layout scoping has no job: every face (or the faceless record
    itself) gets a text-only tree."""
    faces = bulk.get("card_faces") or []
    if not phase_names:
        out: list[ConceptTree] = []
        for face in faces or [bulk]:
            tree = _text_only_tree(face, bulk, oracle_id=oracle_id)
            if tree is not None:
                out.append(tree)
        return out
    if bulk.get("layout") in _TEXT_ONLY_EXCLUDED_LAYOUTS or len(faces) != 2:
        return []
    out: list[ConceptTree] = []
    for face in faces:
        if _face_key(face.get("name")) in phase_names:
            continue
        tree = _text_only_tree(face, bulk, oracle_id=oracle_id)
        if tree is not None:
            out.append(tree)
    return out


# ── task #92 — KNOWN-TOKENS SUBSTRATE ──────────────────────────────────────
# phase's Token effect node (the CreateToken payload) carries the PREDEFINED
# token's printed body — types / power / toughness / colors / whatever
# keywords or static abilities its OWN static-ability parser DOES decompose —
# but for a token whose ability is an activated cost ("{1}, {T}, Sacrifice
# this token: …" — the Mutagen cycle) or a granted triggered ability the
# static parser doesn't unpack (the WOE Role cycle's "Enchanted creature
# has…"), the Token node is a bare shell: no ``static_abilities``, no
# ``keywords``, nothing. That ability text is NOT missing upstream — it lives
# in phase's own ``known-tokens.toml`` data file (``ensure_known_tokens``
# above), one ``[[token]]`` entry per predefined token id, carrying a
# ``rules_text`` string plus a ``[token.body]`` sub-table (``display_name`` /
# ``core_types`` / ``subtypes`` / ``supertypes``).
#
# THE JOIN: a source card's raw phase record carries ``metadata.
# related_token_ids`` — the toml ``id``(s) of every predefined token it can
# create. A card creating exactly one predefined token type has one id; a
# card offering a CHOICE of Role (WOE's "Young Hero Role" vs "Royal" tokens
# both showing up on Cut In's ``related_token_ids``, per the shared per-SET
# ``source_card_names`` census) has several — so the id list alone doesn't
# disambiguate WHICH token a given Token effect node instantiates. The
# reliable disambiguator is the Token node's OWN ``name`` field (phase always
# parses this correctly — it's what prints on the token): "Young Hero Role"
# for Cut In, matched against toml's ``display_name`` "Young Hero" (the toml
# omits the trailing " Role" subtype suffix phase's Token node name carries).
#
# THE ATTACHMENT SEAM: one extra zero-unit TEXT-ONLY ``ConceptTree`` per
# distinct matched token, appended to the SAME per-oid tuple :func:`build_trees`
# returns (the ADR-0038 W2c text-only-face precedent, mirrored exactly — see
# :func:`_text_only_tree`). This is deliberate: every existing lane that asks
# "does ANY tree for this card do X" (``_concept_any_face``, the crosswalk's
# own per-oid union in ``signals.py``) already iterates the WHOLE tuple, so a
# card that creates a Mutagen token gets "this card's stuff includes a +1/+1
# counter maker" for free, with ZERO changes to any consuming lane — while a
# card that creates no predefined token (the overwhelming majority) gets an
# unchanged, single-tree-per-face tuple. No new tree IDENTITY, no widening of
# any structural walk — purely additive.
#
# GAP-GATED, NOT AN OVERRIDE: only fires when the card's own Token node
# carries no ``static_abilities`` and no keyword the token's rules text doesn't
# spell as a keyword line — and then carries only the lines the node leaves out
# (:func:`_unparsed_rules_text`). A Vibranium token's node carries its
# Indestructible but not its "{T}: Add {C}. This mana can't be spent to cast a
# nonartifact spell." (CR 111.10w), so its tree is that mana line. A predefined
# token phase DOES fully decompose (a bare vanilla keyword token, say) is left
# alone; this substrate never second-guesses a structural parse that already
# exists.
#
# ADJUDICATED ALLOWLIST (task #92, widened task #95): a corpus-wide sweep of
# every predefined token this gap-gate matches found 34 distinct token
# identities with NONEMPTY ``rules_text`` (a much larger set of identities
# carries BLANK ``rules_text`` — a vanilla creature token with no ability at
# all, e.g. a plain Zombie/Soldier/Goblin — those never produce a tree
# regardless of this allowlist: :func:`_known_token_tree` returns ``None``
# for blank text). Task #95 (Dan's 2026-07-13 directive: adjudicate EVERY
# remaining identity, wire what's real) re-swept all 34 and widened the
# wired set from 2 to 8; task #np_roles finished the sweep FOR REAL — the
# four deferred WOE-Role-cycle identities plus the whole single-creator
# tail, every one individually adjudicated (WIRED below / ALREADY-SERVED
# / GENUINE NON-SIGNAL in the residue list further down), widening the
# wired set to 15 — the corpus-discipline bar (every membership delta
# gets a verified reason) applied per identity, not mass-enabled:
#
# * "Mutagen" (task #92; the TMT cycle) — "{1}, {T}, Sacrifice this token:
#   Put a +1/+1 counter on target creature." opens ``plus_one_makers``
#   (CR 122.1) via :func:`~mtg_utils._analysis.tree_synthesis.
#   _arm_plus_one_makers`.
# * "Young Hero" (task #92; the WOE cycle) — "Whenever this creature
#   attacks, if its toughness is 3 or less, put a +1/+1 counter on it"
#   opens the SAME ``plus_one_makers`` lane, same mechanism.
# * "Powerstone" / "Gold" (task #95) — "{T}: Add {C}. This mana can't be
#   spent to cast a nonartifact spell." / "Sacrifice this token: Add one
#   mana of any color." each open ``ramp`` (CR 106.1/605.1a) via
#   :func:`~mtg_utils._analysis.tree_synthesis._arm_known_token_ramp`.
#   "Vibranium" (2026-11-01; CR 111.10w) — Powerstone's mana line beside
#   indestructible — joins them; its restriction is read by
#   ``roles.DeckMana`` the way a printed rock's is (CR 106.6).
# * "Lander" (task #95; re-adjudicated by the lf_ramp convention change,
#   2026-07-13) — "…Sacrifice this token: Search your library for a basic
#   land card, put it onto the battlefield tapped…" opens ``ramp`` (CR
#   701.23/701.23a for the search; the land-fetch-to-battlefield = ramp
#   boundary is the template's ramp convention, matching Rampant Growth /
#   Nature's Lore / Wayfarer's Bauble, which now ALL tag ``ramp``) via
#   ``tree_synthesis._arm_land_fetch_ramp``'s real ``ramp`` node on the
#   zero-unit token tree. Originally wired to ``tutor`` through the
#   ``synth_tutor`` rescue under the pre-lf_ramp convention; the corpus
#   diff at the flip moved all 20 Lander creators tutor -> ramp.
# * "Map" (task #95) — "…Sacrifice this artifact: Target creature you
#   control explores…" opens ``explore_makers`` (CR 701.44a) via
#   :func:`~mtg_utils._analysis.tree_synthesis._arm_known_token_explore`.
# * "Junk" (task #95) — "…Sacrifice this artifact: Exile the top card of
#   your library. You may play that card this turn…" opens
#   ``impulse_top_play`` (CR 601.3b/116) via
#   :func:`~mtg_utils._analysis.tree_synthesis.
#   _arm_known_token_impulse_top_play`.
# * "Wicked" (task #95; one of the WOE Role cycle) — "…When this Aura is
#   put into a graveyard from the battlefield, each opponent loses 1
#   life." opens ``lifeloss_makers`` scope "opponents" (CR 119.3) via
#   :func:`~mtg_utils._analysis.tree_synthesis.
#   _arm_known_token_lifeloss_opponents`.
# * "Cursed" (task #np_roles; CR 111.10j) — "Enchanted creature has base
#   power and toughness 1/1." opens the NEW ``single_target_neutralize``
#   lane (CR 613.4b layer 7b; the Darksteel Mutation class, previously
#   unserved as an answer shape by ANY lane) via ``_arm_known_token_
#   single_target_neutralize``'s marker.
# * "Royal" (task #np_roles; CR 111.10m) — "…gets +1/+1 and has ward
#   {1}." opens ``protection_grant`` (CR 702.21a; the suit-up branch a
#   real ward Aura like Shield of the Oversoul already fires) via
#   ``_arm_known_token_ward_grant``'s marker.
# * "Sorcerer" (task #np_roles; CR 111.10n) / "Shard" (Niko Aris's "{2},
#   Sacrifice this enchantment: Scry 1, then draw a card.") — both carry
#   a fixed Scry, ALWAYS own-library curation (CR 701.22a), opening
#   ``topdeck_selection`` via ``_arm_known_token_topdeck_scry``'s marker.
#   The Shard's draw half is a per-token one-shot cantrip — the system's
#   own convention tags NO draw-doer key for a bare cantrip (Opt fires
#   none), so topdeck_selection is the whole genuine serve.
# * "Wizard" (Mage's Attendant) — "{1}, Sacrifice this creature: Counter
#   target noncreature spell…" opens ``counter_control`` (CR 701.6a) via
#   ``_arm_known_token_counter_spell``'s REAL ``counter_spell`` concept.
#   A 1-creator population is a valid serve (niche is never skip; the
#   toml's OTHER Wizard identities — a mana wizard, a ping wizard — have
#   no gap-gated creator today and join per-id if one ever appears).
# * "Contract" (Scriv, the Obligator) — "…Otherwise, its controller loses
#   2 life." on an Aura Scriv attaches to a creature AN OPPONENT controls
#   opens ``lifeloss_makers`` scope "opponents" (CR 119.3; the Wicked
#   precedent) via ``_arm_known_token_lifeloss_contract``'s marker.
# * "Spellgorger Weird" (Ral and the Implicit Maze) — "Whenever you cast
#   a noncreature spell, put a +1/+1 counter on this creature." opens
#   ``spellcast_matters`` through the PRE-EXISTING
#   ``_arm_spellcast_matters`` bucket-B arm (its trigger idiom matches
#   the token text verbatim) — allowlist-only, zero new arm code.
#
# EVERYTHING ELSE the sweep found is DOCUMENTED RESIDUE — each individually
# adjudicated (task #95), not a blanket deferral:
#
# * Treasure (337 cards) / Food (140) / Clue (26) / Blood (41) — ALREADY
#   fully covered without this substrate at all: ``_resource_token_makers``
#   reads the Token node's own printed ``types``/subtypes (Treasure/Food/
#   Clue/Blood), never the ability text — verified at task #95 by probing
#   2 creators each (e.g. Dire Fleet Hoarder / Contract Killing for
#   Treasure) against ``extract_signals``: ``treasure_makers`` /
#   ``food_makers`` / ``clue_makers`` / ``blood_makers`` already fire.
#   Enabling their ability text here would be pure redundancy.
# * Eldrazi Scion / Eldrazi Spawn — ALSO already fully covered, but by a
#   DIFFERENT mechanism than Treasure/Food/Clue/Blood: every corpus
#   creator (Vile Redeemer, Grave Birthing, Corpsehatch, Essence Feed, …)
#   structures the "Sacrifice this token: Add {C}." grant as a SIBLING
#   ``GenericEffect``/``GrantAbility`` static node right after the Token
#   creation (phase's own inline-grant idiom for simple sac-for-mana
#   tokens), which ``crosswalk_signals.granted_mana_defs`` already reads
#   — ``ramp`` fires at baseline for all 4 probed creators. The known-
#   tokens gap-gate still matches these two identities (the raw ``Token``
#   node itself carries neither ``static_abilities`` nor ``keywords`` — the
#   grant lives on the NEXT sibling node, not the Token node), but wiring
#   them here would be pure redundancy through a second path.
# * Virtuous (1 card: Ellivere of the Wild Court) — "…gets +1/+1 for each
#   enchantment you control" is itself an enchantments-matter PAYOFF, but
#   Ellivere already fires ``enchantments_matter`` at baseline via the
#   GENERIC ``make_token`` Enchantment-subject read every Role-token
#   creator gets (a Role token's own core type is Enchantment/Aura, so
#   ``_artifacts_enchantments_matter``'s token-maker branch fires
#   regardless of ability text). The devotion-style per-enchantment
#   SCALING nuance isn't separately captured, but the lane already opens.
# * Monster (+1/+1 + trample; CR 111.10k) — task #np_roles adjudicated
#   this one OUT deliberately, not deferred: the real durable-Aura analogs
#   (Rancor, Unflinching Courage, Elephant Guide — corpus-probed this
#   session) fire NO keyword-grant key at all, because
#   ``_keyword_grant_lanes``'s suit-up branch is PROTECTIVE-keywords-only
#   by design (trample is in ``_AURA_EQUIP_KW`` for the Aura-subgroup
#   grant, never the suit-up recipient) and the +1/+1 is a durable Aura
#   buff no lane reads either. Wiring Monster would make a Role-token
#   creator fire a key the real Rancor-class cards don't — an
#   inconsistency, not a serve. If a trample-suit-up lane is ever built,
#   Monster joins it via one marker arm.
# * Devil ("When this creature dies, it deals 1 damage to any target.") —
#   ALREADY SERVED: all 3 creators (Dance with Devils, Devils'
#   Playground, Make Mischief) fire ``direct_damage`` at baseline via
#   ``has_nested_damage_reaching_player``'s CreateToken token-ability
#   read (that lane's own docstring names Dance with Devils).
# * Moloid ("Whenever this token attacks, you may mill a card.") —
#   ALREADY SERVED: the sole creator (Return of the Mole Man) fires
#   ``mill_makers`` + ``graveyard_makers`` at baseline.
# * Whale ("When this creature dies, create a 9/9 … Kraken…") — ALREADY
#   SERVED: Reef Worm fires ``token_maker`` for Fish AND Whale AND Kraken
#   at baseline (phase's related-token chain) plus ``self_death_payoff``.
# * Pest ("Whenever this token attacks, you gain 1 life.") — ALREADY
#   SERVED, and the toml join is WRONG for the sole creator: Ribtruss
#   Roaster's own printed grant is "When this token dies, you gain 1
#   life" (a DIFFERENT Pest identity than the attack-variant its
#   ``related_token_ids`` point at), and ``lifegain_makers`` already
#   fires at baseline off that quoted grant. Wiring the attack-variant
#   text would attach a WRONG ability — exactly the mistake the
#   per-identity allowlist exists to prevent.
# * Elemental (Furygale Flocking / The Wandering Minstrel: "Trample,
#   haste") / Cat Soldier (Brimaz: "Vigilance") / Dalek ("Menace"; sole
#   creator City of the Daleks is a Planechase plane — ZERO commander-
#   legal creators) / Lightning Rager / Spark Elemental ("Trample, haste"
#   + an end-step self-sac housekeeping trigger) — GENUINE NON-SIGNAL:
#   bare combat keywords on a token body; no lane reads "my tokens have
#   trample/haste/vigilance/menace" as a mechanic (there is no
#   trample/haste/vigilance/menace-matters key), and the creation itself
#   already fires ``token_maker`` + ``type_matters`` at baseline. The
#   cares-about test finds no payoff population whose doers are
#   keyword-carrying-token makers.
# * Forest Dryad (Awaken the Woods / Jyoti / Staff of Titania: '{T}: Add
#   {G}.') / Mutavault (Mutable Explorer: '{T}: Add {C}.' + the manland
#   activation) — GENUINE NON-SIGNAL by the ``_ramp`` lane's OWN land
#   split (CR 305 vs 106.1): a basic-equivalent single-color/single-{C}
#   land tap is MANA BASE, never ramp — a real Forest / Mutavault card
#   doesn't fire ``ramp``, so the token twin must not either (the token
#   twin mirrors its real-card twin; wiring was prototyped and
#   removed this task once the lane's own gate proved it inert; the
#   lf_ramp convention change doesn't touch this — these are LAND tokens,
#   and the mana-base carve-out stands). Creation
#   already fires ``token_maker`` + ``land_creatures_matter`` /
#   ``has_changeling`` at baseline.
# * Citizen (Planewide Celebration) — the sole creator's token is the
#   VANILLA 2/2 Citizen; the nonempty-rules Citizen identity its
#   ``related_token_ids`` also carry never name-matches a gap-gated Token
#   node with substance to add. ``token_maker``/``type_matters`` already
#   fire. GENUINE NON-SIGNAL.
# * Tuktuk the Returned ("Tuktuk the Returned is legendary.") — the
#   rules_text is a characteristic marker (CR 205.4 supertype), not an
#   ability; no legendary-DOER lane exists (``legends_matter`` is the
#   payoff side), and Tuktuk the Explorer already fires ``token_maker`` +
#   ``self_death_payoff``. GENUINE NON-SIGNAL.
_KNOWN_TOKEN_WIRED_DISPLAY_NAMES = frozenset(
    {
        "Mutagen",
        "Young Hero",
        "Powerstone",
        "Lander",
        "Gold",
        "Map",
        "Junk",
        "Wicked",
        # task #np_roles:
        "Cursed",
        "Royal",
        "Sorcerer",
        "Shard",
        "Wizard",
        "Contract",
        "Spellgorger Weird",
        # 2026-11-01: phase carries its Indestructible keyword, not its mana
        # ability (the gate reads past a keyword line).
        "Vibranium",
    }
)


def _iter_raw_dicts(node: object, keep: Callable[[dict], bool]) -> Iterator[dict]:
    """Depth-first walk of a RAW (pre-strict-load) phase JSON fragment, yielding
    every ``dict`` that ``keep`` selects. Deliberately independent of the typed
    mirror schema: the token substrate must still see a node whose OTHER fields
    have drifted (unrecognized-tag drift raises inside ``strict_load_card``,
    never reaches here at all — this walk is plain dict/list recursion over the
    untyped JSON)."""
    if isinstance(node, dict):
        if keep(node):
            yield node
        for v in node.values():
            yield from _iter_raw_dicts(v, keep)
    elif isinstance(node, list):
        for item in node:
            yield from _iter_raw_dicts(item, keep)


#: The fields a ``CreateToken`` replacement names the tokens it adds on (CR
#: 614.1a — "instead create those tokens plus an additional Map token":
#: Worldwalker Helm; "one of each": Academy Manufactor).
_RAW_TOKEN_SPEC_FIELDS = ("additional_token_spec", "ensure_token_specs")


def _keyword_names(keywords: object) -> tuple[str, ...]:
    """A raw ``keywords`` list's entries as strings. A parameterised keyword (a
    dict, ``{"Ward": …}``) becomes its repr, which no rules-text line spells, so
    :func:`_unparsed_rules_text` never reads it as accounted for."""
    if not isinstance(keywords, list):
        return ()
    return tuple(k if isinstance(k, str) else repr(k) for k in keywords)


def _iter_raw_token_creations(
    node: object,
) -> Iterator[tuple[str, bool, tuple[str, ...]]]:
    """``(token name, phase parsed a static ability, the keywords phase parsed)``
    for every token ``node`` (a RAW phase record fragment) creates: each ``Token``
    effect (a CreateToken payload — always carries its own ``name``) and each
    token spec a ``CreateToken`` replacement adds (:data:`_RAW_TOKEN_SPEC_FIELDS`
    — its name on ``characteristics.display_name``, its parsed substance on the
    spec's ``static_abilities`` and the characteristics' ``keywords``)."""
    for token in _iter_raw_dicts(node, lambda d: d.get("type") == "Token"):
        if "name" in token:
            yield (
                str(token.get("name") or ""),
                bool(token.get("static_abilities")),
                _keyword_names(token.get("keywords")),
            )
    holders = _iter_raw_dicts(node, lambda d: any(map(d.get, _RAW_TOKEN_SPEC_FIELDS)))
    for holder in holders:
        for field in _RAW_TOKEN_SPEC_FIELDS:
            specs = holder.get(field)
            for spec in specs if isinstance(specs, list) else (specs,):
                if not isinstance(spec, dict):
                    continue
                chars = spec.get("characteristics") or {}
                name = chars.get("display_name") or spec.get("script_name") or ""
                yield (
                    str(name),
                    bool(spec.get("static_abilities")),
                    _keyword_names(chars.get("keywords")),
                )


def _unparsed_rules_text(rules_text: str, keywords: tuple[str, ...]) -> str | None:
    """The part of a known token's ``rules_text`` its Token node leaves out, or
    ``None`` when the node carries a keyword the text doesn't account for (phase
    parsed something this join can't line up, so it is left alone).

    A line naming only keywords the node carries is parsed: a Vibranium token's
    node carries ``Indestructible`` but not its mana ability (CR 111.10w), so the
    gap is the mana line alone. A node with no keywords leaves the whole text."""
    carried = {k.casefold() for k in keywords}
    named: set[str] = set()
    rest: list[str] = []
    for line in rules_text.splitlines():
        words = {w.strip().casefold() for w in line.split(",")}
        if line.strip() and words <= carried:
            named |= words
        else:
            rest.append(line)
    if named != carried:
        return None
    return "\n".join(rest).strip()


def _known_token_display_name_candidates(token_name: str) -> tuple[str, ...]:
    """Normalize a Token node's own printed ``name`` against toml
    ``display_name`` conventions. phase's Role-token Token nodes carry the
    FULL subtype suffix ("Young Hero Role"); the toml's ``display_name`` is
    just the Role's proper name ("Young Hero") — the ``token.body.subtypes``
    array is what carries "Role" instead. Tries the exact name first, then
    the suffix-stripped form."""
    name = (token_name or "").strip()
    if not name:
        return ()
    if name.endswith(" Role"):
        return (name, name[: -len(" Role")])
    return (name,)


_KNOWN_TOKENS_FALLBACK_ASSET = "known_tokens_fallback.toml"


def _known_tokens_fallback_path() -> Path:
    """The committed fallback the trees read where the tag ships no file."""
    return (
        Path(__file__).resolve().parent.parent / "data" / _KNOWN_TOKENS_FALLBACK_ASSET
    )


def _parse_known_tokens_toml(text: str) -> dict[str, dict] | None:
    """toml text -> ``{id: {display_name, rules_text, core_types, subtypes,
    supertypes}}``, or ``None`` on any parse failure. Shared by the live
    fetch and the committed fallback below."""
    import tomllib

    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return None
    entries = data.get("token")
    if not isinstance(entries, list):
        return None
    out: dict[str, dict] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        tid = entry.get("id")
        if not tid:
            continue
        body = entry.get("body") or {}
        out[tid] = {
            "display_name": body.get("display_name") or "",
            "rules_text": (entry.get("rules_text") or "").strip(),
            "core_types": tuple(body.get("core_types") or ()),
            "subtypes": tuple(body.get("subtypes") or ()),
            "supertypes": tuple(body.get("supertypes") or ()),
        }
    return out


@functools.cache
def _known_tokens_index() -> dict[str, dict] | None:
    """toml token ``id`` -> ``{display_name, rules_text, core_types,
    subtypes, supertypes}``.

    Prefers the LIVE tag-pinned ``known-tokens.toml`` (:func:`_phase.
    ensure_known_tokens` — the full ~600-entry file, fetched once and
    cached), so a future widening of ``_KNOWN_TOKEN_WIRED_DISPLAY_NAMES``
    needs no code change here. Falls back to the small COMMITTED subset at
    ``mtg_utils/data/known_tokens_fallback.toml`` — carrying only the
    identities this task actually wires — whenever the live file can't be
    fetched/read (offline, cold cache, CI: :mod:`mtg_utils.testkit`-driven
    tests must stay network-independent). ``None`` only if BOTH fail (the
    fallback ships in the package, so this is theoretical short of a
    corrupted install).

    The live file's parse (6 MB of toml, ~0.4 s) is cached as a pickle beside it
    (``_sidecar.load_pickle_sidecar``: stale when the toml is newer), versioned by
    this module's own bytes, so an edit to the parser re-parses on its own."""
    import hashlib
    import sys

    from mtg_utils import _phase
    from mtg_utils._sidecar import load_pickle_sidecar

    path = _phase.ensure_known_tokens()
    if path is not None:
        try:
            parser = hashlib.sha256(Path(__file__).read_bytes())
            parser.update(f"|py{sys.version_info[0]}.{sys.version_info[1]}".encode())
            parsed = load_pickle_sidecar(
                path,
                path.with_name(path.name + ".parsed.pkl"),
                version_tag=int(parser.hexdigest()[:15], 16),
                value_key="tokens",
                build_fn=lambda: _parse_known_tokens_toml(path.read_text()),
                validate=lambda value: isinstance(value, dict),
            )
        except OSError:
            parsed = None
        if parsed is not None:
            return parsed

    try:
        text = _known_tokens_fallback_path().read_text()
    except OSError:
        return None
    return _parse_known_tokens_toml(text)


def _known_token_tree(
    entry: dict, *, oracle_id: str, text: str | None = None
) -> ConceptTree | None:
    """One matched known-tokens.toml entry as a zero-unit text-only
    ``ConceptTree`` (the ADR-0038 W2c shape), or ``None`` for a blank
    ``rules_text`` (nothing to carry — e.g. a vanilla creature token that
    already fully round-trips through the Token node's own printed body).
    ``text`` is the part of the rules text the Token node leaves out
    (:func:`_unparsed_rules_text`); the whole text when not given."""
    from mtg_utils._card_ir.crosswalk import ConceptTree

    rules_text = entry["rules_text"] if text is None else text
    if not rules_text:
        return None
    return ConceptTree(
        name=entry["display_name"],
        oracle_id=oracle_id,
        units=(),
        card_types=entry["core_types"],
        card_subtypes=entry["subtypes"],
        card_supertypes=entry["supertypes"],
        cmc=0,
        power=None,
        has_printed_cost=False,
        oracle=rules_text,
    )


def _known_token_trees(rec: dict, *, oracle_id: str) -> list[ConceptTree]:
    """Every predefined-token ability tree ``rec`` (one raw phase face
    record) creates, gap-gated to the rules text a Token node's parse leaves
    out (see the module comment above): no static ability, and no keyword
    beyond the text's own keyword lines. Empty whenever the
    known-tokens index is unavailable, the card carries no
    ``related_token_ids``, or every Token node phase already fully parsed."""
    index = _known_tokens_index()
    if not index:
        return []
    related_ids = (rec.get("metadata") or {}).get("related_token_ids") or []
    candidates = {
        index[tid]["display_name"].casefold(): index[tid]
        for tid in related_ids
        if tid in index
        and index[tid]["display_name"] in _KNOWN_TOKEN_WIRED_DISPLAY_NAMES
    }
    if not candidates:
        return []
    trees: list[ConceptTree] = []
    seen: set[str] = set()
    for token_name, has_statics, keywords in _iter_raw_token_creations(rec):
        if has_statics:
            continue  # phase already parsed an ability for this token — leave it
        entry = None
        for cand in _known_token_display_name_candidates(token_name):
            entry = candidates.get(cand.casefold())
            if entry is not None:
                break
        if entry is None or entry["display_name"] in seen:
            continue
        text = _unparsed_rules_text(entry["rules_text"], keywords)
        if not text:
            continue  # the node carries all of it, or something the text can't place
        seen.add(entry["display_name"])
        tree = _known_token_tree(entry, oracle_id=oracle_id, text=text)
        if tree is not None:
            trees.append(tree)
    return trees


def face_tree(rec: dict, schema: MirrorSchema, *, oracle_id: str) -> ConceptTree | None:
    """ONE phase face record as its corrected concept tree: drop the branches phase
    misreads, restore the keywords it drops, write renamed shapes back and rewrite
    the shapes it misparses (``branches.apply_misreads``, ``dropped_keywords``,
    ``shape_compat``, ``misparsed_shapes``), strict-load against the
    committed mirror schema, overlay it (``build_concept_tree``, which runs the
    ADR-0038 recovery stage at its tail), then run the named overlay-correction
    stage (ADR-0035 Stage-3b (b)). ``None`` when the record drifts from the schema
    — the honest "nothing structured survives" answer, never a crash. The one
    place the substrate stages are composed; every product below is built from it.
    """
    from mtg_utils._card_ir.crosswalk import build_concept_tree
    from mtg_utils._card_ir.mirror.loader import MirrorDriftError, strict_load_card
    from mtg_utils._card_ir.overlay_corrections import apply_overlay_corrections

    nm = rec.get("name") or ""
    way = split_id(oracle_id)[1]
    rec = corrected_record(rec)
    try:
        root = strict_load_card(settled(rec, way) if way else rec, schema, name=nm)
    except MirrorDriftError:
        return None
    if root is None:
        return None
    return apply_overlay_corrections(
        build_concept_tree(root, name=nm, oracle_id=oracle_id)
    )


def corrected_record(rec: dict) -> dict:
    """ONE phase face record with the record-level corrections applied, in the
    order :func:`face_tree` strict-loads it: drop the branches phase misreads, put
    back the keywords it drops, write renamed shapes back in their old form, type the
    sentences it parks (``oracle``: our own parser over the printed words), give each
    Role token its ability, then rewrite the shapes it misparses."""
    from mtg_utils._card_ir.branches import apply_misreads
    from mtg_utils._card_ir.dropped_keywords import (
        restore_dropped_keywords,
        restore_role_abilities,
    )
    from mtg_utils._card_ir.misparsed_shapes import correct_misparsed_shapes
    from mtg_utils._card_ir.oracle import read_own_words
    from mtg_utils._card_ir.parked_sentences import correct_parked_sentences
    from mtg_utils._card_ir.shape_compat import restore_renamed_shapes

    rec = apply_misreads(rec)  # drop the branches phase misparses (registry rows)
    rec = restore_dropped_keywords(rec)  # the keywords phase drops (shape rows)
    rec = restore_renamed_shapes(rec)  # shapes phase renamed, in their old form
    rec = correct_parked_sentences(rec)  # sentences phase parks, typed
    rec = read_own_words(rec)  # the printed words phase parked, by our own parser
    rec = restore_role_abilities(rec)  # a Role token's ability, whoever typed the token
    return correct_misparsed_shapes(rec)  # shapes phase misparses, rewritten


def drifted_faces(recs: Sequence[dict], schema: MirrorSchema) -> tuple[str, ...]:
    """The names of the face records among ``recs`` that build no tree: their
    corrected record (:func:`corrected_record`) does not strict-load against
    ``schema``, so :func:`face_tree` answers ``None`` for them. Validated without
    building the typed tree, so a scan of every card stays cheap.

    Phase's own records always load: the mirror is generated from them. A face
    that drifts is a correction that wrote a node where the mirror does not take
    it, and the card silently keeps no tree for that face. The v0.131.0 bump's
    ``ClampMin`` unwrap left Doran, Besieged by Time's ``Difference`` amount where
    only some shapes take one, and Doran lost every signal."""
    from mtg_utils._card_ir.mirror.loader import MirrorDriftError, strict_load_card

    drifted = []
    for rec in recs:
        nm = rec.get("name") or ""
        try:
            strict_load_card(corrected_record(rec), schema, name=nm, build=False)
        except MirrorDriftError:
            drifted.append(nm)
    return tuple(drifted)


def build_trees(
    oid: str, recs: Sequence[dict], bulk: dict | None = None
) -> tuple[ConceptTree, ...]:
    """The per-face corrected ``ConceptTree`` tuple for ``oid`` from EXPLICIT phase
    face records — pure (no caching, no ``_phase_record_index`` /
    ``ensure_card_data`` I/O beyond the always-committed mirror schema fixture and
    the known-tokens index's own lazy ``functools.cache``).

    Per face record, in order: the face's own tree (:func:`face_tree`), then the
    predefined-token trees the record creates whose OWN ability text phase's parse
    left blank (:func:`_known_token_trees`); then, when ``bulk`` is threaded, one
    text-only tree per bulk face phase has no record for (ADR-0038 W2c). Every
    tree — phase-built, token, text-only — carries the overlay corrections, so a
    reader never sees an uncorrected node.

    :func:`trees_for` wraps this with the production oid→records lookup + memo;
    :mod:`mtg_utils.testkit` calls it directly against the committed snapshot's
    stored raw phase records (ADR-0039 task #80 step 5), so a signal test builds
    the SAME trees production would with zero ``_phase.ensure_card_data``
    dependency (no phase cache / network in CI). The certain trees
    (ADR-0047 amendment) are this over ``branches.certain_records``."""
    from mtg_utils._card_ir.overlay_corrections import apply_overlay_corrections

    schema = _committed_schema()
    if schema is None:
        return ()
    recs = _each_face_once(tuple(recs))
    trees: list[ConceptTree] = []
    for rec in recs:
        tree = face_tree(rec, schema, oracle_id=oid)
        if tree is not None:
            trees.append(tree)
        trees.extend(
            apply_overlay_corrections(t) for t in _known_token_trees(rec, oracle_id=oid)
        )
    if bulk is not None:
        trees.extend(
            apply_overlay_corrections(t)
            for t in _text_only_trees(bulk, _face_names(recs), oracle_id=oid)
        )
    return tuple(trees)


def seed_trees(oid: str, trees: tuple[ConceptTree, ...]) -> None:
    """Pre-populate the trees memo for ``oid`` (testkit only).

    :func:`trees_for` checks ``_TREES_MEMO`` BEFORE touching
    ``_phase_record_index`` / ``_phase.ensure_card_data`` — so a caller that
    seeds the memo first makes every downstream ``trees_for`` call (the
    production ``_crosswalk_merge`` path included) CI-safe: no phase cache,
    no network, byte-identical trees to what production would build from a
    live phase install. ``mtg_utils.testkit`` is the one caller."""
    _TREES_MEMO[oid] = trees


def seed_fallback_trees(oid: str, trees: tuple[ConceptTree, ...]) -> None:
    """Pre-populate the folded-object fallback memo for ``oid`` (testkit only): a
    card phase has no record for reads ``()`` plain, and these text-only trees
    through ``trees_for(..., text_only_fallback=True)``, as production does with
    phase data present."""
    _TEXT_ONLY_FALLBACK_MEMO[oid] = trees


_RECORDS_MEMO: dict[str, tuple[dict, ...]] = {}


def seed_records(oid: str, recs: Sequence[dict]) -> None:
    """Pre-populate the phase records :func:`phase_records_for` serves
    (testkit only — production reads ``_phase_record_index``)."""
    _RECORDS_MEMO[oid] = tuple(recs)
    _BULK_FACES_MEMO.pop(oid, None)
    _BULK_TREES_MEMO.pop(oid, None)


def _each_face_once(recs: tuple[dict, ...]) -> tuple[dict, ...]:
    """``recs`` with no face twice: phase's card data lists the front of three omen
    cards (Scavenger Regent, Marang River Regent, Bloomvine Regent) a second time, the
    same record but for its ``layout``, and all that face does was read twice. The one
    that says its layout is kept."""
    if len({rec.get("name") for rec in recs}) == len(recs):
        return recs
    said = [rec for rec in recs if "layout" in rec]
    bare = [
        rec
        for rec in recs
        if "layout" not in rec
        and not any({**rec, "layout": one["layout"]} == one for one in said)
    ]
    return tuple(rec for rec in recs if any(rec is one for one in (*said, *bare)))


def phase_records_for(oid: str) -> tuple[dict, ...]:
    """The phase face records for ``oid`` — the testkit's seeded ones
    (:func:`seed_records`), else production's ``_phase_record_index`` — or ``()``;
    for a card read on one way to cast it (``paid_costs.way_id``) its records with that
    way's additional cost settled."""
    oid, way = split_id(oid)
    if way:
        return tuple(settled(rec, way) for rec in phase_records_for(oid))
    recs = _RECORDS_MEMO.get(oid)
    if recs is None:
        index = _phase_record_index()
        recs = index.get(oid) if index is not None else None
    return _each_face_once(tuple(recs or ()))


def memoized_trees(oid: str) -> tuple[ConceptTree, ...] | None:
    """The trees memo's entry for ``oid`` — ``None`` when none is built yet —
    without building one: a per-card memo over these trees keeps the entry it read
    and is valid while it is still the memo's (``_analysis.card_reads``)."""
    return _TREES_MEMO.get(oid)


def read_source(oid: str) -> tuple[ConceptTree, ...] | None:
    """The trees a per-card read of ``oid`` was last read from: its bulk-face
    trees when a read built them (``_BULK_TREES_MEMO``), else its plain ones
    (:func:`memoized_trees`) — ``None`` when neither is built. A memo over a read
    holds while this is still the entry it read (``_analysis.card_reads``)."""
    held = _BULK_TREES_MEMO.get(oid)
    return held if held is not None else _TREES_MEMO.get(oid)


def has_memoized_trees(oid: str) -> bool:
    """Whether the trees memo holds non-empty trees for ``oid`` (testkit only: a
    seed is skipped when real trees are already there; an empty entry, memoized
    when no phase data was available, is re-seeded)."""
    return bool(memoized_trees(oid))


def reads_bulk_faces(card: dict) -> bool:
    """Whether ``trees_for(card, bulk=card)`` holds a text-only tree that
    ``trees_for(card)`` doesn't: a two-face card with a face phase has no record
    for (:func:`_text_only_trees`) — an aftermath card's second half. Its
    bulk-face trees have a memo of their own (``_BULK_TREES_MEMO``), never the
    trees store's."""
    faces = card.get("card_faces") or ()
    if len(faces) != 2 or card.get("layout") in _TEXT_ONLY_EXCLUDED_LAYOUTS:
        return False
    oid = card.get("oracle_id") or ""
    held = _BULK_FACES_MEMO.get(oid)
    if held is None:
        names = phase_face_names(oid)
        held = bool(names) and bool(_text_only_trees(card, names, oracle_id=oid))
        _BULK_FACES_MEMO[oid] = held
    return held


def phase_face_names(oid: str) -> frozenset[str]:
    """The casefolded names of ``oid``'s phase face records (:func:`_face_names`;
    empty when it has none), read off its stored row when the trees store holds
    one, so a warm process never loads the records index for them. These are
    the card's own faces: a predefined token's tree :func:`trees_for` adds
    beside a face's (:func:`_known_token_trees`) is none of them."""
    oid = split_id(oid)[0]
    names = _known_face_names(oid)
    if names is None:
        names = _face_names(phase_records_for(oid))
        _FACE_NAMES[oid] = names
    return names


def _known_face_names(oid: str) -> frozenset[str] | None:
    """:func:`phase_face_names` without the records index: the testkit's seeded
    records, the names this process read, else the stored row's; ``None`` when
    none of them holds ``oid``."""
    recs = _RECORDS_MEMO.get(oid)
    if recs is not None:
        return _face_names(recs)
    names = _FACE_NAMES.get(oid)
    if names is None:
        store = _tree_store()
        names = store.face_names(oid) if store is not None else None
        if names is not None:
            _FACE_NAMES[oid] = names
    return names


def has_phase_records(oid: str) -> bool:
    """Whether :func:`phase_records_for` has records for ``oid``, without decoding
    them: the gate a persisted per-card read keeps, so a process with no phase
    data never stores its empty answers (``_analysis.card_reads``). A card read on one
    way to cast it is not stored: its trees are its own card's, settled."""
    if split_id(oid)[1]:
        return False
    names = _known_face_names(oid)
    if names is not None:
        return bool(names)
    index = _phase_record_index()
    return index is not None and oid in index


@functools.cache
def _tree_store() -> TreeStore | None:
    """The trees store beside phase's card-data (``_card_ir.tree_store``), opened
    once per process; ``None`` with no card-data, or with
    ``MTG_SKILLS_TREE_STORE=none`` (every test but the store's own:
    ``tests/conftest.py``)."""
    import os

    from mtg_utils import _phase
    from mtg_utils._card_ir.mirror.build import SCHEMA_FIXTURE, fixtures_dir
    from mtg_utils._card_ir.tree_store import TreeStore, store_key

    if os.environ.get("MTG_SKILLS_TREE_STORE") == "none":
        return None
    card_data = _phase._card_data_path()  # noqa: SLF001 — ensure_card_data's own path
    if not card_data.is_file():
        return None
    known_tokens = _phase.ensure_known_tokens()  # None: the fallback's bytes key it
    try:
        key = store_key(
            card_data,
            fixtures_dir() / SCHEMA_FIXTURE,
            known_tokens,
            _known_tokens_fallback_path(),
        )
    except OSError:
        return None
    return TreeStore(card_data.with_name(card_data.name + ".trees.sqlite"), key)


def _without(trees: tuple[ConceptTree, ...], taken: str) -> tuple[ConceptTree, ...]:
    """``trees`` with the units ``taken`` names (``paid_costs.HIDDEN``) emptied, each
    in its place: a unit's index is its key."""
    gone = {tuple(map(int, at.split("."))) for at in taken.split(",")}
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit
    from mtg_utils._card_ir.mirror.runtime import TypedMirrorNode

    def empty(unit: AbilityUnit) -> AbilityUnit:
        node = TypedMirrorNode()
        return AbilityUnit(unit.origin, unit.index, node, None, None, (), (), ())

    return tuple(
        replace(
            tree,
            units=tuple(
                empty(unit) if (ti, index) in gone else unit
                for index, unit in enumerate(tree.units)
            ),
        )
        for ti, tree in enumerate(trees)
    )


def trees_for(
    card: dict,
    bulk: dict | None = None,
    *,
    text_only_fallback: bool = False,
) -> tuple[ConceptTree, ...]:
    """The candidate's Layer-2 concept trees by ``oracle_id`` — one per phase
    face record (plus ADR-0038 W2c text-only trees, see below), empty when
    unavailable.

    ``text_only_fallback`` (ADR-0025, keyword-only): opt-in for the
    folded-object path ONLY — when phase covers no face of this record AND
    phase data exists AND ``bulk`` is threaded, synthesize full text-only
    trees (a dungeon / the Ring emblem, which phase never parses). Every
    other caller keeps the default ``False`` and a phase-uncovered card
    degrades to ``()`` — never to text serving (a post-``PHASE_TAG`` new-set
    card must yield no signals, not partial text-derived ones). Fallback
    results live in their own memo so ordinary ``trees_for`` calls on the
    same oid neither see them nor poison them by pre-caching ``()``.

    A DFC / split card shares one ``oracle_id`` across its faces, and phase
    emits one ``card-data.json`` record per face; each face is strict-loaded
    against the committed mirror schema and run through ``build_concept_tree``
    independently — NEVER merged into one tree (a merged tree would corrupt
    card-level reads like ``is_type`` / cmc that only make sense per-face).
    Callers union the per-tree signals instead (ADR-0035/0038 task #74; the
    same per-face-union-of-signals shape ``crosswalk_diff.py`` already
    measures the corpus against). Built lazily then memoized as a tuple (see
    :func:`build_trees` for the pure per-oid construction; :func:`seed_trees`
    lets a caller pre-populate the memo — CI-safe, no phase cache needed). An
    empty tuple covers no oracle_id, no phase record / schema, and every face
    drifting from the committed schema — each degrading the hybrid
    (``signals.extract_signals``) to an empty signal list for that
    card, not a crash (ADR-0039 task #80 step 6: there is no legacy IR path
    left to fall back to; the full commander/brawl-legal corpus census found
    this tuple is never actually empty for a sanctioned card).

    ``bulk`` (ADR-0038 W2c) is the full Scryfall/MTGJSON-shaped record (with
    ``card_faces``) for the same card, supplied explicitly rather than read
    off ``card`` — every OTHER caller (every existing pinned test, the
    ``ir_for`` compat-Card API) stays a pure oracle_id join with ``bulk=None``, the
    default; only the production caller (``signals.py``, which already holds
    the bulk record) threads it. When given, a bulk face with no name-matched
    phase record among this oid's group gets one additional zero-unit
    text-only ``ConceptTree`` carrying its bulk oracle text verbatim (the
    aftermath-second-half gap; see the module comment above). Those trees are
    memoized apart from the plain ones (``_BULK_TREES_MEMO``), so a card's two
    reads never depend on which a process runs first."""
    oid = card.get("oracle_id") or ""
    if not oid:
        return ()
    if HIDDEN in oid:
        # the card without the lines read wrongly (``links.opened``)
        held = _TREES_MEMO.get(oid)
        if held is None:
            plain, _, taken = oid.partition(HIDDEN)
            whole = trees_for({**card, "oracle_id": plain})
            held = _TREES_MEMO[oid] = _without(whole, taken)
        return held
    own, way = split_id(oid)
    if way:
        # one way to cast the card: its own records, settled as each tree is built
        # (:func:`face_tree`), beside its own trees and in no store
        held = _TREES_MEMO.get(oid)
        if held is None:
            held = _TREES_MEMO[oid] = build_trees(oid, phase_records_for(own))
        return held
    if text_only_fallback:
        # ADR-0025 folded objects ONLY (the fold path is the sole caller that
        # opts in): a phase-uncovered object gets full text-only trees. Its
        # OWN memo — a plain trees_for(card) on the same oid (a preset scan, a
        # provenance walk) must neither see these trees nor poison this path
        # by pre-caching () in the shared memo (order-independence).
        if oid in _TEXT_ONLY_FALLBACK_MEMO:
            return _TEXT_ONLY_FALLBACK_MEMO[oid]
        normal = trees_for(card, bulk=bulk)
        if normal:
            # Phase covers it — the fallback adds nothing; serve the normal
            # trees so a playable card is NEVER text-served through this flag.
            _TEXT_ONLY_FALLBACK_MEMO[oid] = normal
            return normal
        index = _phase_record_index()
        if index is None or bulk is None:
            # No phase data at all: empty, never text-serving — the
            # 2026-07-25 ruling that killed the regex degradation path
            # applies to folded objects too.
            _TEXT_ONLY_FALLBACK_MEMO[oid] = ()
            return ()
        out = build_trees(oid, (), bulk=bulk)
        _TEXT_ONLY_FALLBACK_MEMO[oid] = out
        return out
    if bulk is not None and reads_bulk_faces(bulk):
        # The bulk faces add a text-only tree: its own memo, so this read and the
        # plain one below each answer the same whichever runs first.
        held = _BULK_TREES_MEMO.get(oid)
        if held is None:
            held = _BULK_TREES_MEMO[oid] = build_trees(
                oid, phase_records_for(oid), bulk=bulk
            )
        return held
    if oid in _TREES_MEMO:
        return _TREES_MEMO[oid]
    # The trees store holds what ``trees_for(card)`` builds. It is read before the
    # records index, which a stored card never needs; the store exists only
    # beside a card-data file the index is built from.
    store = _tree_store()
    row = store.get(oid) if store is not None else None
    if row is not None:
        _FACE_NAMES[oid] = row.face_names
        _TREES_MEMO[oid] = row.trees
        return row.trees
    index = _phase_record_index()
    if index is None:
        # No phase data AT ALL (a no-sidecar deployment): empty, never
        # text-serving — the 2026-07-25 ruling that killed the regex
        # degradation path applies here too.
        _TREES_MEMO[oid] = ()
        return ()
    recs = index.get(oid) or ()
    # Phase covering no face of this card (the caller did not opt into the
    # ADR-0025 folded-object fallback) is empty, never text-guessing.
    # (Post-PHASE_TAG new-set cards land here after a routine
    # download-mtgjson refresh — they must degrade to no signals, not to
    # partial text serving; the review of 2026-07-25 confirmed this live.)
    out = build_trees(oid, recs, bulk=bulk) if recs else ()
    names = _FACE_NAMES[oid] = _face_names(recs)
    _TREES_MEMO[oid] = out
    if store is not None:
        store.put(oid, names, out)
    return out


def object_facts(card: dict, *, zone: FactsZone = "any") -> ObjectFacts:
    """The card's facts off its corrected trees (``reads.object_facts_of``: every
    face's types, changeling, keywords, the types it has only off the battlefield)
    and its colors, mana value and {X} off the record — what ``reads.filter_admits``
    asks of an object. ``zone`` says where the caller looks at it: a permanent
    (``"battlefield"``), a card or spell (``"elsewhere"`` — Grist is a creature
    there), or ``"any"`` (``filter_admits`` decides per filter)."""
    from mtg_utils._card_ir.crosswalk.reads import object_facts_of
    from mtg_utils.card_colours import card_colours

    cmc = card.get("cmc")
    return object_facts_of(
        trees_for(dict(card)),
        zone=zone,
        colors=card_colours(card) or frozenset(),
        mana_value=int(cmc) if isinstance(cmc, (int, float)) else None,
        x_cost="{X}" in (card.get("mana_cost") or ""),
    )
