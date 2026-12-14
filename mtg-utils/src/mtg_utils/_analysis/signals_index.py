"""oracle_id -> signal-ident sidecar over the FULL bulk pool (task #90).

``extract_signals`` (``signals.py``) is deterministic per card — its
output depends only on the card's own record + the source code of the
crosswalk lane stack, never on process state. That means every fresh CLI /
server process re-pays the same ~2-4 minute whole-pool pass the moment a
consumer scans the entire bulk (``card_search`` with a ``--preset`` filter,
deck-forge's commander-discovery novelty sweep, a cube's balance/archetype
audit). This module persists ``oracle_id -> sorted tuple of "key|scope|
subject" idents`` ONE TIME per (bulk, signal-source-code) pair so every
later load is a pickle deserialize, not a crosswalk re-run. It stores two ident
sets per card, with the membership floor and without it (see "Configuration"
below).

Beside the idents it persists ``oracle_id -> the names of the theme presets
whose concept arm holds`` (``theme_presets.concept_arms_holding``): a concept
arm walks the card's signal trees, which the idents can't answer, so before
this the tuner's first ramp / card-draw / board-wipe page built trees for the
whole pool in every process — 86 of a precon tune's 119 s (backlog (l),
2026-10-23). The build already holds every card's trees for its extraction, so
the arms cost it little: blink's, whose live arm runs a second, membership-free
extraction per card (about 40 s of the ~2 min build), reads the maker half off
the extraction the build already holds (``Preset.concept_signals``).

Sidecar lives at ``<bulk_path>.signals.pkl`` — same physical-placement
convention as ``_mtgjson.rulings_index`` (``<AllPrintings.json>.rulings.pkl``),
which is the freshest precedent this module mirrors: its own atomic
tmp-file-then-rename write, its own inline version-tagged read/write pair
(rather than routing through ``_sidecar.py``'s ``$TMPDIR``-keyed JSON
helpers, which back a different family of caches — the tuner's per-query
scratch dumps and ``engine``'s lane-density sweep — not a card-data sidecar
that lives beside the bulk file itself).

This module was also evaluated against ``_sidecar.py``'s pickle-sidecar
PAIR — ``load_pickle_sidecar`` / ``write_pickle_sidecar``, the helper
``bulk_loader.load_bulk_cards`` and ``rules_lookup.load_rules`` both
migrated onto — and deliberately stays hand-rolled instead of adopting it.
That pair's on-disk shape is fixed at ``{"version": <int>, value_key:
value}`` (one flat value under one key) with a single mtime-vs-source
staleness gate; this sidecar's actual payload is SIX independent
top-level keys (``version``, ``content_hash``, ``bulk_identity``,
``index``, ``no_membership``, ``concepts``) checked by three separate equality
gates, staled by a whole-source-tree content hash rather than one file's
mtime — the exact thing the "Invalidation" section above explains mtime alone
can't safely give this cache (the ``creature_recursion`` lesson). Nesting the extra
keys under one ``value_key``, or smuggling ``content_hash`` +
``bulk_identity`` into ``version_tag`` (whose declared type is a plain
``int``), would both change the on-disk key set — silently invalidating
(one-time, safe, but real) every ``.signals.pkl`` a user already has on
disk, which is exactly the byte-for-byte compatibility a migration here
must not break. So ``_read_sidecar`` / ``_write_sidecar`` stay hand-rolled;
only the *pattern* (tmp-file-then-replace, version-tag gate) is shared
with the two migrated callers, not the helper functions themselves.

# Invalidation (the load-bearing part)

A hand-bumped version constant is NOT the invalidation key (the
``creature_recursion`` v0.20 lesson: a cache nobody's version gate watched
kept serving stale output past a lane fix). Instead every load computes a
content hash over:

  * every ``.py`` file transitively reachable from
    ``mtg_utils._analysis.signals`` and ``mtg_utils.theme_presets`` (the
    concept arms' home) by following ``mtg_utils``-internal
    imports — module-level AND lazy (inside a function body) — via
    :func:`signal_source_files`. This is a live AST walk, not a
    hand-maintained list: adding a new lane helper, threading a new
    corrections pass, or editing any file already in the graph changes the
    hash on its own, with no second place to remember to update. The walk
    runs every load; only each file's import read is memoized, keyed by the
    sha256 of the file's bytes (in-process, and persisted under ``$TMPDIR``),
    so a memoized walk is the one a fresh parse would produce.
  * ``_phase.PHASE_TAG`` (a phase-rs bump changes the Card IR the crosswalk
    reads even when no ``mtg_utils`` file changes).
  * ``SIGNALS_SIDECAR_VERSION`` (bumped only for an on-disk payload SHAPE
    change, e.g. adding a new field to the stored record — never used as a
    substitute for the content hash above).

A payload whose stored hash doesn't match a freshly-computed one, or whose
bulk-file identity (path + mtime_ns + size) doesn't match the current bulk
file, is treated as absent — silently rebuilt, never served stale.

The rebuild holds an exclusive lock (``_sidecar.exclusive_lock`` on
``<bulk_path>.signals.pkl.lock``) and re-reads the sidecar once it has it: of
several processes that find the index stale at once (a precon rerun's parallel
workers right after a lane edit), one builds and the others wait for it and
read what it wrote, instead of each paying the ~2 min pass.

# Configuration (the trap)

``extract_signals`` takes ``vocab`` / ``include_membership`` /
``text_only_fallback`` knobs; a sidecar entry is only valid for the SAME
effective config a caller runs live. The sidecar stores exactly two:

  * ``index``: ``extract_signals`` at its DEFAULTS (``vocab=CREATURE_SUBTYPES``,
    ``include_membership=True``): what ``theme_presets.signal_keys_for`` /
    ``_signal_idents_for`` and ``engine._signal_freq`` call live.
  * ``no_membership``: the same at ``include_membership=False`` (what a card
    does, not what it is), what ``theme_presets._signal_idents_for(...,
    include_membership=False)`` calls live: the tuner's card gates and pair
    reads and the commander-need reads (``need_model._card_idents(...,
    membership=False)``: ``typal_payoff_for`` asks it of every card a need page
    or the scoreboard's need-share scan tests), each over pool cards and
    candidates, not one commander at a time. Before it was stored, its live
    extraction was most of a tribal precon's tune (2026-12-12).

Both come from ONE extraction per card (``signals.extract_signal_pair``: the
floor only appends to the lane pass's list, so the floor-free set is that list
before the floor, with the spell-copy cross-open read against it). The two are
Signal-free ident sets, so a caller needing ``Signal`` objects without the floor
(``signals._membership_free_signals``, ``discovery._commander_lanes``, the blink
concept arm) still extracts live;
any other configuration (another ``vocab``, ``text_only_fallback``) is never
served from here.

Switch: ``MTG_SKILLS_SIGNALS_INDEX=none`` turns the index off (the tests' setting,
``tests/conftest.py``): :func:`load_signals_sidecar`, the one door every reader and
the build goes through, then reads nothing, builds nothing, writes nothing and
answers ``None``, the no-index answer every caller already handles (a live
per-card extraction). A test of the index itself deletes the variable.
"""

from __future__ import annotations

import contextlib
import hashlib
import os
import pickle
import sys
from collections.abc import Callable, Iterable, Sized
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from mtg_utils._import_closure import hash_files, source_files
from mtg_utils._sidecar import exclusive_lock

if TYPE_CHECKING:
    from mtg_utils._analysis.signals import Signal

# 2: the ``concepts`` payload key (the theme presets' concept arms).
# 3: the ``no_membership`` payload key (the idents without the membership floor).
SIGNALS_SIDECAR_VERSION = 3
_SIGNALS_SIDECAR_SUFFIX = ".signals.pkl"

# oracle_id -> sorted tuple of "key|scope|subject" idents (empty tuple for a
# card with zero signals — a real, cacheable answer, not "unknown").
SignalsIndex = dict[str, tuple[str, ...]]
# oracle_id -> sorted names of the theme presets whose concept arm holds (empty
# tuple when none does — again a real answer).
ConceptIndex = dict[str, tuple[str, ...]]


class SignalsSidecar(NamedTuple):
    """The persisted payload's per-card answers."""

    index: SignalsIndex
    concepts: ConceptIndex
    # oracle_id -> the sorted idents WITHOUT the membership floor (the module
    # docstring's "Configuration"); the same tuple object as ``index``'s where the
    # floor added nothing.
    no_membership: SignalsIndex


# The import-closure roots: the extractor, and the theme presets whose concept
# arms the sidecar also stores (the extractor's closure reaches theme_presets
# today, but only through lazy imports nothing promises to keep).
_ROOT_MODULES = ("mtg_utils._analysis.signals", "mtg_utils.theme_presets")


def _sidecar_path(bulk_path: Path) -> Path:
    return bulk_path.with_name(bulk_path.name + _SIGNALS_SIDECAR_SUFFIX)


def _lock_path(bulk_path: Path) -> Path:
    return bulk_path.with_name(bulk_path.name + _SIGNALS_SIDECAR_SUFFIX + ".lock")


def _ident(sig: Signal) -> str:
    """``Signal(key, scope, subject, ...)`` -> its ``"key|scope|subject"`` id,
    the same identity tuple every producer/consumer dedups signals by. Interned:
    the same ident on many cards is one string object, which the pickle writes
    once."""
    return sys.intern(f"{sig.key}|{sig.scope}|{sig.subject}")


def _idents(sigs: Iterable[Signal]) -> tuple[str, ...]:
    return tuple(sorted(_ident(s) for s in sigs))


#: ``progress(done, total)`` — called every :data:`PROGRESS_EVERY` records and once
#: at the end, from whichever thread runs the build. ``total`` is the record count
#: (0 when the iterable has no length).
ProgressHook = Callable[[int, int], None]
PROGRESS_EVERY = 1000
_progress_hook: ProgressHook | None = None


def set_progress_hook(hook: ProgressHook | None) -> None:
    """Install the process-wide progress reporter the on-demand build calls
    (``load_signals_index`` with no explicit ``progress``). The deck-forge hub
    installs one that pushes the build's progress to the browser; a CLI keeps
    the stderr default. One per process — the build is a process-wide,
    one-time pass."""
    global _progress_hook  # noqa: PLW0603 — the one process-wide reporter
    _progress_hook = hook


_stderr_decile_seen: list[int] = [-1]


def _stderr_progress(done: int, total: int) -> None:
    """The default reporter: one stderr line each time the pass crosses a new
    10%, so a terminal caller can see it moving."""
    if not total or not done:
        return
    decile = 10 * done // total
    if decile > _stderr_decile_seen[0]:
        _stderr_decile_seen[0] = decile if done < total else -1
        pct = 100 * done // total
        print(f"mtg-utils: signals index {pct}% ({done}/{total})", file=sys.stderr)


def build_signals_index(
    records: Iterable[dict], *, progress: ProgressHook | None = None
) -> SignalsIndex:
    """oracle_id -> sorted idents, over EVERY record carrying an ``oracle_id`` —
    :func:`build_signals_sidecar`'s idents alone, without the concept arms.

    Public + importable so a corpus-verification harness can build the exact
    same idents this module persists, over any record list it likes."""
    return build_signals_sidecar(records, progress=progress, concepts=False).index


def build_signals_sidecar(
    records: Iterable[dict],
    *,
    progress: ProgressHook | None = None,
    concepts: bool = True,
) -> SignalsSidecar:
    """Every per-card answer the sidecar persists, in one pass over EVERY record
    carrying an ``oracle_id``: its sorted idents with the membership floor and
    without it (one extraction, ``signals.extract_signal_pair``) and (when
    ``concepts``) the theme presets whose concept arm holds
    (``theme_presets.concept_arms_holding``, the same live predicates a preset
    match runs).

    ``progress`` (optional) is told ``(done, total)`` once at the start (done 0),
    every ``PROGRESS_EVERY`` records, and once at the end — the meter a caller
    mid-request shows.

    One entry per distinct ``oracle_id`` — the first record seen wins; later
    printings of the same card share the oracle_id and produce byte-identical
    signals (their oracle text / type line / keywords are the same card), so
    which printing gets processed never changes the stored result. Extracts at
    the two configurations the module docstring's "Configuration" section names,
    and no other.

    Each card's idents are memoized in ``theme_presets``
    (``remember_signal_idents``) before its concept arms run, so an arm that
    reads the card's signal keys (ramp) doesn't extract them a second time — the
    same values a seed from this sidecar writes there."""
    from mtg_utils._analysis.signals import extract_signal_pair
    from mtg_utils.theme_presets import concept_arms_holding, remember_signal_idents

    total = len(records) if isinstance(records, Sized) else 0
    index: SignalsIndex = {}
    no_membership: SignalsIndex = {}
    concept_index: ConceptIndex = {}
    done = 0
    if progress is not None:
        progress(0, total)  # the start: a reporter's clock begins here, not 1000 in
    for rec in records:
        done += 1
        if progress is not None and done % PROGRESS_EVERY == 0:
            progress(done, total)
        oid = rec.get("oracle_id")
        if not oid or oid in index:
            continue
        sigs, bare = extract_signal_pair(rec)
        index[oid] = _idents(sigs)
        bare_idents = _idents(bare)
        # One object where the floor added nothing: the pickle writes it once.
        no_membership[oid] = index[oid] if bare_idents == index[oid] else bare_idents
        if concepts:
            remember_signal_idents(oid, index[oid], no_membership[oid])
            concept_index[oid] = concept_arms_holding(rec, signals=sigs)
    if progress is not None:
        progress(done, total or done)
    return SignalsSidecar(index, concept_index, no_membership)


# ── Version gate: an AST-audited import closure (``_import_closure``) ──────


def signal_source_files(*extra_roots: str) -> tuple[Path, ...]:
    """Every ``.py`` file transitively reachable from ``_analysis.signals`` and
    ``theme_presets`` (:data:`_ROOT_MODULES`), and from ``extra_roots`` (a reader
    of the signal path keying its own cache: the job reads) — the file set whose
    content can change ``extract_signals``'s output or a concept arm's, found by
    a fresh walk every call (``_import_closure.source_files``), so a new lane
    module is picked up at once. Deliberately conservative: a module reachable
    here but not read at runtime still counts — over-invalidating costs one
    wasted rebuild; under-invalidating serves stale signals silently. The serve
    specs (``signal_specs/``) are in the set since the voltron floor's plan read
    asks ``avenue_spec_for`` during extraction, so a spec edit rebuilds the
    index (accepted 2026-11-01: a spec edit can change a card's signals). A walk with
    ``extra_roots`` is a superset of the plain one, so the import memo it
    persists still holds every read the plain walk needs."""
    return source_files(*_ROOT_MODULES, *extra_roots, persist=True)


def _content_hash(*extra_roots: str) -> str:
    """SHA-256 over every signal-source file's bytes + ``PHASE_TAG`` +
    ``SIGNALS_SIDECAR_VERSION`` — the sidecar's actual version key. ANY byte
    change anywhere in the reachable source graph, a phase-rs bump, or a
    sidecar-shape bump changes this hash and silently invalidates every
    existing sidecar on its next load. With ``extra_roots``, the same over
    their closure too (:func:`signal_source_files`)."""
    from mtg_utils import _phase

    hasher = hashlib.sha256()
    hash_files(hasher, signal_source_files(*extra_roots))
    hasher.update(f"|phase_tag:{_phase.PHASE_TAG}".encode())
    hasher.update(f"|sidecar_version:{SIGNALS_SIDECAR_VERSION}".encode())
    return hasher.hexdigest()


# Public alias: the discovery-sidecar serve fingerprint (engine.py,
# verified-review F8) folds this into its key — the extraction closure is
# half of what defines a Serve's behavior (emitted idents feed the
# Serve.signal_idents arm).
content_hash = _content_hash


def bulk_identity(bulk_path: Path) -> tuple[str, int, int]:
    """A bulk file's identity — path, mtime, size: what a sidecar built from it is
    keyed by, so a re-downloaded bulk invalidates it."""
    st = bulk_path.stat()
    return (str(bulk_path), st.st_mtime_ns, st.st_size)


def _read_sidecar(
    sidecar: Path, bulk_path: Path, content_hash: str
) -> SignalsSidecar | None:
    if not sidecar.exists():
        return None
    try:
        with sidecar.open("rb") as f:
            payload = pickle.load(f)
    except (pickle.PickleError, EOFError, OSError):
        return None
    if not isinstance(payload, dict):
        return None
    if payload.get("version") != SIGNALS_SIDECAR_VERSION:
        return None
    if payload.get("content_hash") != content_hash:
        return None
    if payload.get("bulk_identity") != bulk_identity(bulk_path):
        return None
    index = payload.get("index")
    concepts = payload.get("concepts")
    no_membership = payload.get("no_membership")
    if not all(isinstance(m, dict) for m in (index, concepts, no_membership)):
        return None
    return SignalsSidecar(index, concepts, no_membership)


def _write_sidecar(
    sidecar: Path, built: SignalsSidecar, content_hash: str, bulk_path: Path
) -> None:
    """Best-effort atomic write; a failure just means the next call rebuilds."""
    payload = {
        "version": SIGNALS_SIDECAR_VERSION,
        "content_hash": content_hash,
        "bulk_identity": bulk_identity(bulk_path),
        "index": built.index,
        "no_membership": built.no_membership,
        "concepts": built.concepts,
    }
    tmp = sidecar.with_name(sidecar.name + ".tmp")
    try:
        with tmp.open("wb") as f:
            pickle.dump(payload, f, protocol=pickle.HIGHEST_PROTOCOL)
        tmp.replace(sidecar)
    except OSError:
        if tmp.exists():
            with contextlib.suppress(OSError):
                tmp.unlink()


def load_signals_index(
    bulk_path: Path | None,
    records: list[dict] | None = None,
    *,
    progress: ProgressHook | None = None,
) -> SignalsIndex | None:
    """Return the oracle_id -> signal-ident index for *bulk_path*: the
    ``index`` half of :func:`load_signals_sidecar`, which says how it's served
    and built."""
    sidecar = load_signals_sidecar(bulk_path, records, progress=progress)
    return None if sidecar is None else sidecar.index


def load_signals_sidecar(
    bulk_path: Path | None,
    records: list[dict] | None = None,
    *,
    progress: ProgressHook | None = None,
) -> SignalsSidecar | None:
    """Return the persisted per-card answers for *bulk_path* — the
    oracle_id -> signal-ident index, the same without the membership floor, and
    the oracle_id -> concept-arm index.

    ``None`` means "nothing to serve" — no bulk path, or the file isn't
    present — the caller's existing no-sidecar behavior (per-card live
    compute) is the correct, graceful fallback; this function never raises
    to force a consumer onto the sidecar.

    Builds the sidecar on first touch (a one-time whole-pool
    ``extract_signals`` + concept-arm pass — ~2 min over the full bulk — logged to
    stderr so a caller mid-request isn't left wondering why it's slow, with
    ``progress`` — or the hook :func:`set_progress_hook` installed, or the stderr
    default — told how far along it is) and persists it; every subsequent call
    for the same bulk + source code is a pickle deserialize. Pass *records* when
    the caller already holds the loaded bulk list (``bulk_loader.load_bulk_cards``
    is itself cached, so omitting it just adds one cheap cache hit, never a
    re-parse). The build runs under the cross-process lock the module docstring
    describes: a caller that finds another process building waits, then reads
    that process's sidecar."""
    if os.environ.get("MTG_SKILLS_SIGNALS_INDEX") == "none":
        return None
    if bulk_path is None:
        return None
    bulk_path = Path(bulk_path)
    if not bulk_path.is_file():
        return None

    content_hash = _content_hash()
    sidecar = _sidecar_path(bulk_path)
    cached = _read_sidecar(sidecar, bulk_path, content_hash)
    if cached is not None:
        return cached

    def _say_waiting() -> None:
        print(
            "mtg-utils: another process is building the signals index; waiting "
            "for it...",
            file=sys.stderr,
        )

    with exclusive_lock(_lock_path(bulk_path), on_wait=_say_waiting):
        # Built by whoever held the lock while this process waited.
        cached = _read_sidecar(sidecar, bulk_path, content_hash)
        if cached is not None:
            return cached

        if records is None:
            from mtg_utils.bulk_loader import load_bulk_cards

            records = load_bulk_cards(bulk_path)

        print(
            f"mtg-utils: building signals index over {len(records)} cards "
            f"(one-time ~2 min pass; cached at {sidecar})...",
            file=sys.stderr,
        )
        built = build_signals_sidecar(
            records, progress=progress or _progress_hook or _stderr_progress
        )
        _write_sidecar(sidecar, built, content_hash, bulk_path)
    return built


_BASE_RATES: dict[tuple, dict[str, float] | None] = {}


def ident_base_rates(bulk_path: Path | None = None) -> dict[str, float] | None:
    """The share of the indexed pool carrying each ``key|scope|subject`` ident
    (ADR-0061: a lane's specificity — Combat's ``attack_matters|you|`` on 6% of
    the pool, surveil's ``scry_surveil_matters|you|`` on 0.1%), from the
    persisted sidecar, memoized per process; ``None`` when there is no bulk to
    read (CI, a no-sidecar deployment), so a caller keeps its no-rate order."""
    from mtg_utils.bulk_loader import default_bulk_path

    try:
        path = bulk_path or default_bulk_path()
    except Exception:  # noqa: BLE001 - no bulk configured: no rates
        return None
    key = (str(path),)
    if key not in _BASE_RATES:
        idx = load_signals_index(path) or {}
        n = len(idx)
        counts: dict[str, int] = {}
        for idents in idx.values():
            for ident in idents:
                counts[ident] = counts.get(ident, 0) + 1
        _BASE_RATES[key] = {i: c / n for i, c in counts.items()} if n else None
    return _BASE_RATES[key]
