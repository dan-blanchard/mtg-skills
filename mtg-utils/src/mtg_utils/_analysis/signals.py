"""Deterministic signal extraction — the discovery-engine keystone.

A ``Signal`` is a precisely-scoped fact pulled from a card's oracle text: what it
cares about / triggers on, *whose* resource it concerns (scope), and — when the
clause names one — the *subject* it cares about (a creature subtype). Scope and
subject are part of the signal's identity, which is how we avoid overgeneralization:
a card that benefits from an opponent's graveyard yields ``graveyard_matters`` scoped
``opponents`` (never a generic one that would justify self-mill), and a Goblin lord
yields ``type_matters`` with ``subject="Goblin"`` (never collapsed into a generic
"creatures matter").

Production extraction is structural (ADR-0035): ``extract_signals`` resolves
the card's per-face concept trees (``_ir_lookup.trees_for``), runs
``lanes.extract_crosswalk_signals`` over each, unions by
``(key, scope, subject)``, and applies ONE merge-level
membership floor across all faces. The shared value type and text primitives live
in ``signal_base`` / ``text_reads`` / ``membership_floor``.

``coverage_gate`` reports the extractor's own blind spots (zero-signal / only-generic
/ scope-uncertain / partial-parse) — the "queue it, don't silently drop it" check
(ADR-0009) tests run over extractor output to find cards needing agent scoping.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from typing import NamedTuple

from mtg_utils._analysis import signal_keys
from mtg_utils._analysis._subtypes import (
    CREATURE_SUBTYPES,
)
from mtg_utils._analysis.card_reads import card_read
from mtg_utils._analysis.signal_base import (
    _GENERIC_KEYS,
    Signal,
    _clauses,
    _tinybones_scope,
    clauses,
)
from mtg_utils._analysis.text_reads import (
    _DISCARD_OUTLET_SWEEP_RE,
    _LURE_MATTERS_PLAN_MIRROR,
    _PLAY_FROM_TOP_FLOOR_MIRROR,
    _PLAY_FROM_TOP_MIRROR,
    _VOLTRON_EQUIP_RE,
    _voltron_double_strike_beater,
    _voltron_land_scaler,
    _voltron_self_heroic,
    _voltron_self_pump,
    _voltron_self_recurs,
    _voltron_self_unblockable,
)
from mtg_utils.card_classify import classifying_keywords, get_oracle_text
from mtg_utils.card_ir import Card

# Public surface re-exported by this facade. Listed here so the re-export
# imports above are not pruned as "unused" — external consumers and tests still
# do `from mtg_utils._analysis.signals import <name>`.
__all__ = [
    "_VOLTRON_EQUIP_RE",
    "Signal",
    "_tinybones_scope",
    "_voltron_double_strike_beater",
    "_voltron_land_scaler",
    "_voltron_self_heroic",
    "_voltron_self_pump",
    "_voltron_self_recurs",
    "_voltron_self_unblockable",
    "clauses",
    "coverage_gate",
    "extract_signal_pair",
    "extract_signals",
    "folded_object_records",
    "producible_static_keys",
    "rank_deck_signals",
    "signal_keys",
    "tribal_payoff_subjects",
]


# ── The structural serving seam (ADR-0035) ────────────────────────────────────


def _branch_confidence(
    record: dict,
    sigs: list[Signal],
    keywords: frozenset[str],
    vocab: frozenset[str],
) -> list[Signal]:
    """``sigs`` with every HIGH signal that rests only on a branch another player
    picks, or only a natural top die face reaches, served at LOW confidence: an
    ident the card's certain trees don't produce
    (``signal_trees.branch_certain_idents``). An ident both reads produce keeps
    the full read's confidence, so a high read of the same (key, scope, subject)
    wins."""
    from mtg_utils._analysis.signal_trees import branch_certain_idents

    kept = branch_certain_idents(record, keywords=keywords, vocab=vocab)
    if kept is None:
        return sigs
    return [
        replace(s, confidence="low")
        if s.confidence == "high" and (s.key, s.scope, s.subject) not in kept
        else s
        for s in sigs
    ]


def extract_signals(
    record: dict,
    *,
    vocab: frozenset[str] = CREATURE_SUBTYPES,
    include_membership: bool = True,
    text_only_fallback: bool = False,
) -> list[Signal]:
    """The production signal-extraction path: ``signal_trees_for(record,
    bulk=record)`` resolves the card's per-face SIGNAL trees (corrected +
    synthesized — ADR-0047's second product), ``extract_crosswalk_signals``
    runs the structural lanes over EACH one (unioned by ``(key, scope,
    subject)``, never a merged multi-face tree — that would corrupt card-level
    reads like ``is_type`` / cmc that only make sense per-face), and the
    card-type / cares-about MEMBERSHIP floor (``apply_membership_floor``) runs
    ONCE more, over every face together, when ``include_membership`` (see that
    function's docstring for the per-face-isolation gap it closes).

    A card with no ``oracle_id`` / no phase record / no committed mirror schema
    (``trees_for`` returns ``()``) degrades to an empty signal list, not a
    crash — and never to text-guessing. ADR-0025 folded-object references
    (a ventured dungeon / meld result / the Ring) are handled one level up:
    ``_deck_signal_stats`` unions ``folded_object_records``' own structural
    signals into the commander's — this function extracts ONE record."""
    trees, out, add = _lane_signals(
        record, vocab, text_only_fallback=text_only_fallback
    )
    if not include_membership:
        return _spell_copy_cross_open(record, out)
    return _with_membership(trees, record, out, add, vocab)


class SignalPair(NamedTuple):
    """One card's signals with the membership floor and without it."""

    with_membership: list[Signal]
    without_membership: list[Signal]


def extract_signal_pair(
    record: dict, *, vocab: frozenset[str] = CREATURE_SUBTYPES
) -> SignalPair:
    """``extract_signals(record, vocab=vocab)`` and ``extract_signals(record,
    vocab=vocab, include_membership=False)`` from ONE lane pass. The floor and the
    cross-opens it gates only append to the lane pass's list (the floor reads the
    list, never rewrites an entry), so the floor-free answer is that list as it
    stood before the floor, with the spell-copy cross-open read against it, as
    ``include_membership=False`` reads it. The signals index's build stores both
    (``signals_index.build_signals_sidecar``)."""
    trees, out, add = _lane_signals(record, vocab, text_only_fallback=False)
    without = _spell_copy_cross_open(record, list(out))
    return SignalPair(_with_membership(trees, record, out, add, vocab), without)


def _lane_signals(
    record: dict, vocab: frozenset[str], *, text_only_fallback: bool
) -> tuple[Sequence, list[Signal], Callable[[Signal], None]]:
    """The card's signal trees, the structural lanes' signals over them (deduped
    by ident, branch confidence applied), and the deduping ``add`` the membership
    floor appends through: the part of :func:`extract_signals` both
    configurations share."""
    from mtg_utils._analysis.lanes import extract_crosswalk_signals
    from mtg_utils._analysis.signal_trees import signal_trees_for

    # ADR-0038 W2c: `record` is already the bulk record — thread it as `bulk`
    # so `trees_for` can synthesize text-only trees for phase-missing faces
    # (aftermath second halves, one split gap) off the bulk face text.
    # ``text_only_fallback`` opts a wholly phase-uncovered FOLDED OBJECT into
    # full text-only synthesis (ADR-0025); ordinary cards keep the default and
    # degrade to no signals.
    trees = signal_trees_for(record, bulk=record, text_only_fallback=text_only_fallback)
    out: list[Signal] = []
    seen: set[tuple[str, str, str]] = set()

    def _add(sig: Signal) -> None:
        ident = (sig.key, sig.scope, sig.subject)
        if ident in seen:
            return
        seen.add(ident)
        out.append(sig)

    keywords = frozenset(k for k in classifying_keywords(record) if isinstance(k, str))
    lane_sigs = [
        sig
        for tree in trees
        for sig in extract_crosswalk_signals(
            tree, keywords=keywords, vocab=vocab, all_trees=trees
        )
    ]
    for sig in _branch_confidence(record, lane_sigs, keywords, vocab):
        _add(sig)
    return trees, out, _add


def _spell_copy_cross_open(record: dict, out: list[Signal]) -> list[Signal]:
    """``out`` with the spell-copy -> spellcast cross-open appended where it holds
    (both configurations read it), returned."""
    # ADR-0027 spell-copy → spellcast cross-open reconciliation: the regex
    # `extract_signals` path UNCONDITIONALLY cross-opens spellcast_matters (low) from
    # any spell_copy_makers card (a spell-copier is a spellslinger wanting a dense I/S
    # base — an inline producer of the deleted regex engine). Now that BOTH
    # spell_copy_makers
    # AND spellcast_matters are migrated, that inline producer's output is stripped from
    # the regex set (line 150), so the hybrid re-supplies it from the final merged set:
    # fire whenever spell_copy_makers ends up in `out` (the regex `spell-copy` keyword
    # OR the IR provides it) and spellcast not already present. The `spellcast not in
    # out` guard is the dedup; an earlier `spell_copy not in regex_signals` gate broke
    # once spellcast migrated (storm/replicate carry the keyword in the regex set, so it
    # wrongly blocked the re-supply for them). Low confidence, you-scope.
    out_keys = {s.key for s in out}
    if "spell_copy_makers" in out_keys and "spellcast_matters" not in out_keys:
        out.append(
            Signal("spellcast_matters", "you", "", "", record.get("name", ""), "low")
        )
    return out


def _with_membership(
    trees: Sequence,
    record: dict,
    out: list[Signal],
    add: Callable[[Signal], None],
    vocab: frozenset[str],
) -> list[Signal]:
    """``out`` (the lane pass's signals) with the membership floor applied, the
    spell-copy cross-open read after it, and the cross-opens only this
    configuration reads: :func:`extract_signals` at ``include_membership=True``."""
    from mtg_utils._analysis.lanes import apply_membership_floor
    from mtg_utils._card_ir.crosswalk import puts_away_a_card_you_dont_own

    apply_membership_floor(trees, record, out, add, vocab=vocab)
    # The keys the cross-opens below read: the set after the floor, before the
    # spell-copy cross-open appends to it.
    out_keys = {s.key for s in out}
    _spell_copy_cross_open(record, out)
    # ADR-0027 β gain_control cross-open reconciliation. The regex include_membership
    # cross-open ties two LOW-confidence theft-archetype tells to gain_control: (1) it
    # opens the wants_theft sibling when a body has gain_control OR rewards permanents
    # "you control but DON'T OWN"; (2) it opens a LOW gain_control on a theft-PAYOFF
    # commander that only says "don't own" with no structural form (Gonti Canny, Tasha,
    # Vaan, Don Andres, Arvinox, Nita, Laughing Jasper Flint, Nathan Drake, Thieving
    # Amalgam / Varmint, Tinybones Bauble Burglar, Sentinel of Lost Lore, Staff of Eden
    # — 13 commanders). gain_control now migrates, so the hybrid DROPS every regex
    # gain_control (the LOW cross-open included) and the regex cross-open's
    # `gain_control in keys_now` test sees the deleted producer's absence — re-run both
    # tells against
    # the MERGED key set, gated on include_membership (the regex cross-open's gate).
    # wants_theft IS migrated (ADR-0034 split), so the hybrid drops the regex firing;
    # re-open it against the merged set — incl. a structural-theft commander (Memnarch,
    # Dragonlord Silumgar, Nihiloor, Empress Galina) whose gain_control comes only from
    # the IR, not the deleted regex. Re-add the LOW
    # gain_control for the 13 "don't own" payoff commanders the hybrid dropped (no
    # structural form). Matches the spell_copy reconciliation pattern above. CR 800.4a.
    gc_now = "gain_control" in out_keys
    dont_own = re.search(
        r"you (?:cast|control|own)?[^.]{0,25}?(?:do not|don't) own",
        get_oracle_text(record) or "",
        re.IGNORECASE,
    ) and not any(puts_away_a_card_you_dont_own(t) for t in trees)
    # _matters sweep (ADR-0034): the theft split. The HIGH steal-and-cast DOERS
    # ride the IR kept mirror as theft_makers; the LOW gain_control / don't-own
    # cross-open — a steal commander that WANTS the theft package run — is
    # wants_theft. Both theft_makers and wants_theft migrate, so the hybrid drops
    # EVERY regex wants_theft. Re-run that cross-open condition against the MERGED
    # key set (gain_control in out_keys — from the IR arm or this reconciliation OR
    # dont_own) to restore the LOW wants_theft on the battlefield-steal + don't-own
    # commanders. Mirrors the deleted regex engine's producer (`if gain_control
    # in keys_now or dont_own: add wants_theft LOW`).
    if (gc_now or dont_own) and "wants_theft" not in out_keys:
        out.append(
            Signal("wants_theft", "opponents", "", "", record.get("name", ""), "low")
        )
    if dont_own and not gc_now:
        out.append(Signal("gain_control", "you", "", "", record.get("name", ""), "low"))
    # ADR-0027 topdeck_stack / topdeck_selection cross-open reconciliation. The
    # regex include_membership path cross-opens the sibling top-of-library lanes
    # from a play-from-top body (Gwenom, Glarb, Reality Chip curate their top to set
    # up what they play), gated on the byte-identical _PLAY_FROM_TOP_MIRROR /
    # _FLOOR_MIRROR — it adds a LOW topdeck_selection AND a LOW topdeck_stack. BOTH
    # now migrate (v28), so the hybrid DROPS both regex LOW cross-opens. Re-run the
    # EXACT gate against the reminder-stripped oracle and re-add each LOW key the
    # merged set lacks — mirroring the deleted regex engine's producer (`if
    # play_from_top mirror: add topdeck_selection LOW; add topdeck_stack LOW`). Both
    # cross-opens were LOW so neither fed has_other_plan. CR 116.
    out_now = {s.key for s in out}
    if "topdeck_stack" not in out_now or "topdeck_selection" not in out_now:
        _pft_text = re.sub(r"\([^)]*\)", " ", get_oracle_text(record) or "")
        if any(
            _PLAY_FROM_TOP_MIRROR.search(cl) or _PLAY_FROM_TOP_FLOOR_MIRROR.search(cl)
            for cl in _clauses(_pft_text)
        ):
            if "topdeck_stack" not in out_now:
                out.append(
                    Signal(
                        "topdeck_stack",
                        "you",
                        "",
                        "",
                        record.get("name", ""),
                        "low",
                    )
                )
            if "topdeck_selection" not in out_now:
                out.append(
                    Signal(
                        "topdeck_selection",
                        "you",
                        "",
                        "",
                        record.get("name", ""),
                        "low",
                    )
                )
    # ADR-0027 graveyard scope/origin/zone (SIDECAR v29) — discard_outlet →
    # graveyard_matters cross-open reconciliation. The regex include_membership path
    # cross-opens graveyard_matters from a discard-OUTLET body (a loot / rummage /
    # discard-to-pay engine fills the graveyard, so the discarded cards become GY
    # fuel — Niambi reanimates, Mishra recurs artifacts), gated on the
    # byte-identical _DISCARD_OUTLET_SWEEP_RE (the EXACT deleted SWEEP producer,
    # per-clause). BOTH discard_outlet (v26) AND graveyard_matters (v29) now
    # migrate, so the hybrid DROPS every regex graveyard_matters — incl. this LOW
    # cross-open. The IR path re-supplies the genuine per-card graveyard hooks, but
    # a discard-outlet body that fills the GY without a structured recursion (a bare
    # loot, no "graveyard" word) carries no IR graveyard_matters, so re-run the
    # EXACT gate against the merged set and re-add the LOW key when the merged lacks
    # it — mirroring the deleted regex engine's producer. The cross-open was LOW
    # so it never fed has_other_plan. CR 701.8a.
    out_now = {s.key for s in out}
    if "graveyard_matters" not in out_now:
        _gy_text = re.sub(r"\([^)]*\)", " ", get_oracle_text(record) or "")
        if any(_DISCARD_OUTLET_SWEEP_RE.search(cl) for cl in _clauses(_gy_text)):
            out.append(
                Signal(
                    "graveyard_matters",
                    "you",
                    "",
                    "",
                    record.get("name", ""),
                    "low",
                )
            )
    # ADR-0027 Cluster D blocked_matters cross-open reconciliation. The regex
    # include_membership path cross-opens blocked_matters from a LURE body (a
    # lure / must-be-blocked commander wants the punish-when-blocked payoffs —
    # Engulfing Slagwurm, Tolarian Entrancer), gated on lure_makers OR the
    # byte-identical _LURE_MATTERS_PLAN_MIRROR. BOTH lure_makers AND
    # blocked_matters now migrate (v36), so the hybrid DROPS the regex LOW
    # cross-open. lure_makers rides the IR (so it's in `out`), but the
    # cross-open's blocked_matters is filtered out as a migrated key — and a lure
    # commander that doesn't ITSELF carry a becomes-blocked trigger has no IR
    # blocked_matters. Re-run the EXACT gate (lure present in the merged set OR the
    # lure mirror) against the merged set and re-add the LOW key when the merged
    # lacks it — mirroring the regex producer at
    # the deleted regex engine. The cross-open was LOW so it never fed
    # has_other_plan.
    # CR 509.1c.
    if "blocked_matters" not in out_now and (
        "lure_makers" in out_now
        or _LURE_MATTERS_PLAN_MIRROR.search(
            re.sub(r"\([^)]*\)", " ", get_oracle_text(record) or "")
        )
    ):
        out.append(
            Signal(
                "blocked_matters",
                "you",
                "",
                "",
                record.get("name", ""),
                "low",
            )
        )
    # ADR-0027 voltron migration (the LAST key): voltron_matters now comes from the IR
    # path (``extract_signals_ir``), which derives its own ``has_other_plan`` from the
    # IR signal lanes directly — so the regex-side reconciliation that re-silenced the
    # regex-path commander-damage tell (the old ``_VOLTRON_SILENCING_PLAN_KEYS`` cross-
    # check) is retired. The IR voltron set is self-consistent; no post-merge fix-up.
    return out


def folded_object_records(
    card: dict, resolve_object: Callable[[str], dict | None]
) -> list[dict]:
    """The separate game-objects a commander's plan deterministically brings
    into play (ADR-0025) — their records, for signal extraction.

    Four fold classes (each a record-level check, no engine needed):

    * a **ventured dungeon** the commander's own oracle NAMES (Scryfall
      ``all_parts`` lists every rules-legal dungeon, so the named one is the
      deterministic one — Acererak → Tomb of Annihilation; a generic venturer
      names none and folds nothing);
    * a **meld result** (``all_parts`` component ``meld_result`` — conditional
      on assembling both halves, but it IS the deck's payoff);
    * two **rules-fixed objects**, one global object per trigger phrase:
      "the ring tempts you" → The Ring, "take the initiative" → Undercity.

    ``resolve_object`` maps an object name to its record (dungeons/emblems are
    excluded from the addable name-index — ``CardPool.resolve_object``
    is the production impl). Returns ``[]`` when nothing folds."""
    text = get_oracle_text(card) or ""
    low = text.lower()
    out: list[dict] = []
    # Oracle-named dungeon. Discovery is a fixed name table (like the phrase
    # map below): the dungeon roster is closed game data, and the MTGJSON
    # adapter's reconstructed ``all_parts`` carries tokens + meld only — the
    # Scryfall-era all_parts dungeon walk has no MTGJSON equivalent. Undercity
    # is deliberately absent here: it folds via its Initiative phrase, never
    # by name (CR 701.58c — you can't venture into it from a plain venture).
    for dungeon in (
        "Dungeon of the Mad Mage",
        "Lost Mine of Phandelver",
        "Tomb of Annihilation",
    ):
        if dungeon.lower() in low:
            obj = resolve_object(dungeon)
            if obj:
                out.append(obj)
    # Meld result — the one all_parts component the adapter does carry.
    for part in card.get("all_parts") or []:
        if part.get("component") == "meld_result" and part.get("name"):
            obj = resolve_object(part["name"])
            if obj:
                out.append(obj)
    # Rules-fixed objects: one global object per trigger phrase.
    for trigger, obj_name in (
        ("the ring tempts you", "The Ring"),
        ("take the initiative", "Undercity"),
    ):
        if trigger in low:
            obj = resolve_object(obj_name)
            if obj:
                out.append(obj)
    return out


@card_read("membership_free_signals")
def _membership_free_signals(card: dict) -> tuple[Signal, ...]:
    """CARD's signals without the membership floor — what it does, not what it is:
    a deck card's share of :func:`_deck_signal_stats`."""
    return tuple(extract_signals(card, include_membership=False))


def _deck_signal_stats(
    records: Sequence[dict | None],
    commander_names: set[str],
    *,
    resolve_object: Callable[[str], dict | None] | None = None,
) -> tuple[
    dict[tuple[str, str, str], int],
    set[tuple[str, str, str]],
    dict[tuple[str, str, str], Signal],
    dict[tuple[str, str, str], int],
    dict[tuple[str, str, str], set[str]],
]:
    """The shared per-card extraction loop backing ``rank_deck_signals`` and
    ``tribal_payoff_subjects``: for every distinct ``(key, scope, subject)``
    ident, its *support* (how many cards feed it), whether the COMMANDER is
    among those cards, the first ``Signal`` seen for it, its HIGH-confidence
    non-commander support (the payoff-grade count — the membership floor's
    own-subtype signals are deliberately LOW and must never read as payoffs),
    and the names of the cards emitting it (the tuner's "cards that care"
    read behind an avenue — ``metrics.focus``).

    ``resolve_object`` (ADR-0025): when supplied, each COMMANDER also unions
    the structural signals of its folded objects (``folded_object_records``) —
    the dungeon it ventures into, the Ring, its meld result — counted as
    commander-emitted (the plan is the commander's; the 99 never fold)."""
    support: dict[tuple[str, str, str], int] = {}
    from_commander: set[tuple[str, str, str]] = set()
    first: dict[tuple[str, str, str], Signal] = {}
    nc_high: dict[tuple[str, str, str], int] = {}
    emitters: dict[tuple[str, str, str], set[str]] = {}
    for card in records:
        if not card:
            continue
        is_cmd = card.get("name") in commander_names
        # Membership signals come from the COMMANDER only (see rank_deck_signals);
        # a deployment with no card data degrades to empty signals, never to
        # text-guessing.
        sigs = (
            extract_signals(card, include_membership=True)
            if is_cmd
            else list(_membership_free_signals(card))
        )
        if is_cmd and resolve_object is not None:
            # Dedupe folded signals against the commander's own by ident —
            # one physical card must contribute at most 1 to support per
            # ident, exactly like the old single-pass fold (2026-07-25
            # review: Frodo + The Ring share combat-damage idents).
            card_idents = {(s.key, s.scope, s.subject) for s in sigs}
            for obj in folded_object_records(card, resolve_object):
                # An object is not a creature and not the commander's body —
                # membership never applies; only what the object DOES folds
                # in. ``text_only_fallback``: a dungeon / the Ring has no
                # phase parse — the fold is the ONE sanctioned text-only
                # synthesis consumer (ADR-0025).
                for sig in extract_signals(
                    obj, include_membership=False, text_only_fallback=True
                ):
                    ident = (sig.key, sig.scope, sig.subject)
                    if ident not in card_idents:
                        card_idents.add(ident)
                        sigs.append(sig)
        for sig in sigs:
            ident = (sig.key, sig.scope, sig.subject)
            support[ident] = support.get(ident, 0) + 1
            if is_cmd:
                from_commander.add(ident)
            elif sig.confidence == "high":
                nc_high[ident] = nc_high.get(ident, 0) + 1
            first.setdefault(ident, sig)
            emitters.setdefault(ident, set()).add(card.get("name") or "")
    return support, from_commander, first, nc_high, emitters


def rank_deck_signals(
    records: Sequence[dict | None],
    commander_names: set[str],
    *,
    resolve_object: Callable[[str], dict | None] | None = None,
) -> list[Signal]:
    """Deck signals deduped by (key, scope, subject) and ranked by relevance.

    Membership signals (own-subtype tribal, voltron fallback) are taken from the
    COMMANDER only — otherwise every creature's race/stat-line floods the deck. A
    signal's *support* (how many cards feed it) drives the ranking. Kept ForgeState-free
    so both the deck-forge engine (``engine.ranked_deck_signals``) and the deterministic
    tuner share one ranking (ADR-0023).

    ``resolve_object`` (ADR-0025): the folded-object resolver — when supplied,
    the commander's signals extend to the objects its plan brings into play
    (see ``folded_object_records``). The engine wires ``state.object_resolver``;
    ``None`` (the CLIs' default) just skips the fold."""
    support, from_commander, first, _nc_high, _emitters = _deck_signal_stats(
        records, commander_names, resolve_object=resolve_object
    )
    return _ranked_from_stats(support, from_commander, first)


def _ranked_from_stats(
    support: dict[tuple[str, str, str], int],
    from_commander: set[tuple[str, str, str]],
    first: dict[tuple[str, str, str], Signal],
) -> list[Signal]:
    return sorted(
        first.values(),
        key=lambda s: (
            (s.key, s.scope, s.subject) in from_commander,
            support[(s.key, s.scope, s.subject)],
            s.confidence == "high",
        ),
        reverse=True,
    )


def _payoffs_from_stats(
    first: dict[tuple[str, str, str], Signal],
    nc_high: dict[tuple[str, str, str], int],
) -> frozenset[str]:
    subjects: set[str] = set()
    for ident in first:
        key, _scope, subject = ident
        if key != signal_keys.TYPE_MATTERS or not subject:
            continue
        # HIGH-confidence non-commander emissions only: the go-wide
        # membership floor emits own-subtype type_matters at LOW confidence
        # (Birds of Paradise → Bird) — membership, never a payoff.
        if nc_high.get(ident, 0) >= 1:
            subjects.add(subject)
    return frozenset(subjects)


@dataclass(frozen=True)
class DeckSignals:
    """One extraction pass over the counted deck, every read a tune needs."""

    ranked: list[Signal]  # ``rank_deck_signals``' order
    payoff_subjects: frozenset[str]  # ``tribal_payoff_subjects``
    # The ``(key, scope, subject)`` idents the COMMANDER itself emits at HIGH
    # confidence (its folded objects included, ADR-0025) — record-level, so a
    # transform commander's faces and a folded Ring count, where ``Signal.source``
    # (the face name) would not; its LOW own-type membership emissions excluded.
    # The tuner's focus treats these avenues as the deck's own axis: never a
    # near-duplicate, never fed, a main theme whatever their depth.
    commander_idents: frozenset[tuple[str, str, str]]
    # ident -> the names of the deck cards emitting it: the cards that CARE about
    # a lane, as opposed to the (far broader) set whose serve feeds its avenue.
    # ``metrics.focus`` reads it to tell a built theme from a merely fed one.
    emitters: dict[tuple[str, str, str], frozenset[str]]


def read_deck_signals(
    records: Sequence[dict | None],
    commander_names: set[str],
    *,
    resolve_object: Callable[[str], dict | None] | None = None,
) -> DeckSignals:
    """``rank_deck_signals`` + ``tribal_payoff_subjects`` + the commander's own
    idents from ONE extraction pass. A tune needs all three, and calling the
    helpers separately ran the full per-card lane pass once each per deck (the
    tree build is memoized; the lane pass is not)."""
    support, from_commander, first, nc_high, emitters = _deck_signal_stats(
        records, commander_names, resolve_object=resolve_object
    )
    return DeckSignals(
        ranked=_ranked_from_stats(support, from_commander, first),
        payoff_subjects=_payoffs_from_stats(first, nc_high),
        # HIGH-confidence only: the commander's own LOW membership emissions (a
        # Goblin commander's own-type ``type_matters``, the go-wide floor) are
        # membership, never a lane the deck is built around (ADR-0040 companion,
        # task #101) — they must not waive the tuner's carer floor. The commander
        # zone is read first, so ``first[ident]`` is the commander's instance.
        commander_idents=frozenset(
            ident for ident in from_commander if first[ident].confidence == "high"
        ),
        emitters={ident: frozenset(names) for ident, names in emitters.items()},
    )


def ranked_signals_and_payoffs(
    records: Sequence[dict | None],
    commander_names: set[str],
    *,
    resolve_object: Callable[[str], dict | None] | None = None,
) -> tuple[list[Signal], frozenset[str]]:
    """The ranked signals and the payoff subjects of :func:`read_deck_signals`."""
    read = read_deck_signals(records, commander_names, resolve_object=resolve_object)
    return read.ranked, read.payoff_subjects


def tribal_payoff_subjects(
    records: Sequence[dict | None],
    commander_names: set[str],
    *,
    resolve_object: Callable[[str], dict | None] | None = None,
) -> frozenset[str]:
    """The tribal (``type_matters``) subjects with >=1 NON-COMMANDER card
    emitting the ident — a genuine payoff (ADR-0040 companion, task #101).

    ``_deck_signal_stats`` runs the 99 with ``include_membership=False``, so
    any tribal ident a non-commander card contributes is a real cares-about
    signal, never mere membership; a subject whose ONLY source is the
    commander's own emission (``support - (ident in from_commander)`` == 0)
    is membership only, not a payoff. Feeds ``metrics.focus``'s emerging-
    tribal gate: an *emerging* tribal avenue with no payoff subject is a
    changeling-inflated phantom (every changeling SERVES every tribe's
    avenue once ANY card opens it — see ``signal_specs._subject_spec``'s
    changeling fold — so depth alone over-credits a tribe nobody actually
    built toward), not a real budding theme."""
    _support, _from_commander, first, nc_high, _emitters = _deck_signal_stats(
        records, commander_names, resolve_object=resolve_object
    )
    return _payoffs_from_stats(first, nc_high)


def grant_payloads_for(card: dict) -> tuple:
    """CARD's mass static-grant payloads (ADR-0040 §2, task #97) — the
    card-record facade over ``lanes.extract_grant_payloads``,
    unioned across the card's per-face concept trees (the same per-face
    resolution ``extract_signals`` uses). Empty for a synthetic
    no-``oracle_id`` record or a card phase can't parse — the standard
    no-IR degradation."""
    from mtg_utils._analysis.lanes import extract_grant_payloads
    from mtg_utils._card_ir.trees import trees_for

    out: list = []
    for tree in trees_for(card) or ():
        out.extend(extract_grant_payloads(tree))
    return tuple(out)


# ── Coverage gate — the agent-augmentation (M3) hook ──────────────────────────
# Generic = {creatures_matter}: it fires on "creatures you control" (nearly every


_SELF_MARKER = re.compile(r"\byou\b|\byour\b", re.IGNORECASE)
_THIRD_PARTY_POSSESSIVE = re.compile(
    r"that player's|each opponent's|target opponent's|their (?:hand|graveyard|library)",
    re.IGNORECASE,
)


def _scope_uncertain(text: str) -> bool:
    """True if any clause mixes a self-marker AND a third-party possessive that the
    narrow Tinybones rule did NOT already resolve — the agent's territory."""
    for clause in _clauses(text):
        if (
            _SELF_MARKER.search(clause)
            and _THIRD_PARTY_POSSESSIVE.search(clause)
            and _tinybones_scope(clause) is None
        ):
            return True
    return False


def coverage_gate(
    card: dict, signals: list[Signal], ir: Card | None = None
) -> tuple[bool, str]:
    """Report a blind spot: (needs_agent, reason). reason ∈ {zero_signal,
    only_generic, low_confidence, scope_uncertain, partial_parse, ""}. Surfaces
    gaps for agent scoping instead of dropping them silently.

    ADR-0027 A4: when the card's Card IR is a PARTIAL parse (``ir.parse_confidence
    != "full"`` — some clause fell to ``category="other"`` / an unresolved
    trigger), the structural signals may under-report, so the card is flagged
    ``partial_parse`` for the agent to hand-scope. ``ir=None`` (no sidecar /
    synthetic fixture) preserves the pre-A4 behavior exactly — the new reason is
    purely additive and never changes an existing verdict."""
    if not signals:
        return (True, "zero_signal")
    keys = {s.key for s in signals}
    if keys <= _GENERIC_KEYS and not any(s.subject for s in signals):
        return (True, "only_generic")
    # Every signal is a scope guess (Phase B) → the agent should confirm the scoping.
    if all(s.confidence == "low" for s in signals):
        return (True, "low_confidence")
    if _scope_uncertain(get_oracle_text(card) or ""):
        return (True, "scope_uncertain")
    # The IR itself reports an incomplete parse → some clause wasn't structured,
    # so the structural signals may miss a lane. Flag it last (additive; the
    # signal-quality reasons above keep precedence; ir=None → inert).
    if ir is not None and ir.parse_confidence != "full":
        return (True, "partial_parse")
    return (False, "")


def producible_static_keys() -> set[str]:
    """Every scope-bearing, subject-LESS signal key the extractor can emit into
    ``Signal.key`` — the served-key manifest, fed to the key-agreement gate in
    signal_specs.py (ADR-0014). Subject-bearing keys are excluded: they have no
    static spec (signal_specs._subject_spec builds one from the captured subject)
    and so must not be probed with an empty subject.

    The manifest is the single key source: the retired regex producer tables were
    measured to contribute zero keys outside it before deletion (every regex /
    sweep / literal-add key was already manifest-served — 360 == 360, 2026-07-25).
    Lazy import so no lane machinery loads on a bare ``import signals``."""
    from mtg_utils._analysis.lanes import SERVED_SIGNAL_KEYS

    return set(SERVED_SIGNAL_KEYS) - signal_keys.SUBJECT_KEYS
