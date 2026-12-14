"""Unit tests for the oracle_id -> signal-idents sidecar (task #90).

``TestByteEquivalenceAgainstRealSnapshot`` is the correctness bar: the
sidecar must be a pure CACHE of ``extract_signals``'s live output,
never a divergent second system. Every other class uses a monkeypatched
``extract_signals`` + synthetic bulk files so the suite runs in CI
with no real bulk / phase cache / network.
"""

from __future__ import annotations

import importlib
import os
import pickle
import threading
import time

import pytest

import mtg_utils
from mtg_utils import _import_closure, theme_presets
from mtg_utils._analysis import signals_index
from mtg_utils._analysis.signals import Signal
from mtg_utils._sidecar import exclusive_lock


def _sig(key, scope="you", subject=""):
    return Signal(key, scope, subject, "", "Fake Card", "high")


def _fake_extractor(monkeypatch, fake):
    """Stand ``fake`` in for the live extractor, both as ``extract_signals`` (a
    concept arm's live read) and as the build's one-pass ``extract_signal_pair``,
    which answers what ``fake`` answers at each configuration."""
    from mtg_utils._analysis.signals import SignalPair

    monkeypatch.setattr("mtg_utils._analysis.signals.extract_signals", fake)
    monkeypatch.setattr(
        "mtg_utils._analysis.signals.extract_signal_pair",
        lambda rec, **kw: SignalPair(
            fake(rec, **kw), fake(rec, include_membership=False, **kw)
        ),
    )


@pytest.fixture(autouse=True)
def _index_on(monkeypatch):
    """The suite turns the index off (``tests/conftest.py``); these tests are its own."""
    monkeypatch.delenv("MTG_SKILLS_SIGNALS_INDEX", raising=False)


@pytest.fixture(autouse=True)
def _restore_preset_memos():
    """A sidecar build memoizes each card's idents in ``theme_presets`` and a seed
    fills its concept index: put the process-wide memos back after each test, so
    a fake extractor's answers for the synthetic oids here never leak out."""
    memos = (
        theme_presets._SIGNAL_KEY_INDEX,
        theme_presets._SIGNAL_IDENT_INDEX,
        theme_presets._SIGNAL_IDENT_INDEX_NO_MEMBERSHIP,
        theme_presets._CONCEPT_INDEX,
    )
    saved = [dict(m) for m in memos]
    seeded = set(theme_presets._SEEDED_BULK_IDENTITIES)
    yield
    for memo, before in zip(memos, saved, strict=True):
        memo.clear()
        memo.update(before)
    theme_presets._SEEDED_BULK_IDENTITIES.clear()
    theme_presets._SEEDED_BULK_IDENTITIES.update(seeded)


class TestBuildSignalsIndex:
    def test_dedupes_by_oracle_id_first_wins(self, monkeypatch):
        calls = []

        def fake_extract(rec, *_args, **kwargs):
            if kwargs.get("include_membership", True):  # once per card's pair
                calls.append(rec["name"])
            return [_sig("ramp")]

        _fake_extractor(monkeypatch, fake_extract)
        records = [
            {"oracle_id": "oid-1", "name": "Printing A"},
            {"oracle_id": "oid-1", "name": "Printing B"},  # same card, reprint
            {"oracle_id": "oid-2", "name": "Other Card"},
        ]
        index = signals_index.build_signals_index(records)

        assert set(index) == {"oid-1", "oid-2"}
        # Only the FIRST printing of oid-1 was ever extracted.
        assert calls == ["Printing A", "Other Card"]

    def test_skips_records_without_oracle_id(self, monkeypatch):
        _fake_extractor(
            monkeypatch,
            lambda _rec, *_args, **_kwargs: [_sig("ramp")],
        )
        records = [{"name": "No Oracle Id"}, {"oracle_id": "", "name": "Empty"}]
        assert signals_index.build_signals_index(records) == {}

    def test_ident_format_is_key_pipe_scope_pipe_subject(self, monkeypatch):
        _fake_extractor(
            monkeypatch,
            lambda _rec, *_args, **_kwargs: [
                _sig("type_matters", "you", "Goblin"),
                _sig("ramp", "you", ""),
            ],
        )
        records = [{"oracle_id": "oid-1", "name": "Card"}]
        index = signals_index.build_signals_index(records)
        assert index["oid-1"] == ("ramp|you|", "type_matters|you|Goblin")

    def test_empty_signal_list_is_a_real_cached_answer(self, monkeypatch):
        _fake_extractor(
            monkeypatch,
            lambda _rec, *_args, **_kwargs: [],
        )
        records = [{"oracle_id": "oid-1", "name": "Vanilla"}]
        index = signals_index.build_signals_index(records)
        assert index == {"oid-1": ()}


class TestSignalSourceFiles:
    def test_includes_the_known_lane_and_tree_layer_files(self):
        names = {p.name for p in signals_index.signal_source_files()}
        # The lane-facing modules (ADR-0035/0039) named in the task.
        assert "signals.py" in names
        # crosswalk_signals.py was split into the lanes/ subpackage — the
        # closure reaches every lane-family module through its __init__.
        for lane_module in (
            "manifest.py",
            "_shared.py",
            "core_makers.py",
            "board_and_ramp.py",
            "counters_voltron.py",
            "graveyard_lifeloss.py",
            "keyword_mechanics.py",
            "mana_and_wipes.py",
            "card_advantage.py",
            "triggers_damage.py",
            "stax_and_tempo.py",
            "removal_tutors.py",
            "protection_and_sweep.py",
        ):
            assert lane_module in names
        assert "membership_floor.py" in names
        assert "text_reads.py" in names
        assert "signal_base.py" in names
        assert "_subtypes.py" in names
        assert "bridge_ledger.py" in names
        assert "signal_keys.py" in names  # from pkg import submodule form
        # The _card_ir concept-tree layer. crosswalk.py and tree_synthesis.py
        # are packages now — the closure reaches their split modules.
        assert "core.py" in names  # crosswalk/core.py
        assert "reads.py" in names  # crosswalk/reads.py
        assert "_registry.py" in names  # tree_synthesis/_registry.py
        assert "recovery.py" in names
        assert "text_idioms.py" in names
        assert "overlay_corrections.py" in names
        assert "trees.py" in names  # _card_ir/trees.py — the tree owner (ADR-0047)
        assert "signal_trees.py" in names
        assert "schema.py" in names  # mirror/schema.py — codegen'd substrate

    def test_includes_signal_specs_which_the_membership_floor_asks(self):
        # signal_specs/ mostly builds card_search serve/search kwargs from a
        # Signal AFTER extraction, but the voltron floor's plan read asks
        # `avenue_spec_for` DURING extraction (a signal that opens no avenue
        # is no other plan), so a spec edit can change a card's signals and
        # the package belongs in the index's code key (Dan, 2026-11-01:
        # correctness over the rebuild a spec edit costs). Checked by PATH
        # PARTS, not basename: signal_specs is a package
        # (`_analysis/signal_specs/__init__.py`, `core.py`, `data_1.py`, …),
        # so no file in the closure is literally named "signal_specs.py".
        files = signals_index.signal_source_files()
        assert any("signal_specs" in p.parts for p in files)


@pytest.fixture
def fake_closure(tmp_path, monkeypatch):
    """A two-module closure outside the real source tree: ``mtg_utils.zz_root``
    imports ``mtg_utils.zz_lane`` lazily (inside a function, as the real lanes'
    heavy imports are), both served from a temp dir spliced onto
    ``mtg_utils.__path__``, with the import memo's disk copy under a temp
    ``$TMPDIR`` and its in-process copy empty. Returns ``(pkg_dir, new_process)``;
    ``new_process()`` drops the in-process memo, as a fresh process starts."""
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    (pkg / "zz_root.py").write_text(
        "def lazy():\n    import mtg_utils.zz_lane\n", encoding="utf-8"
    )
    (pkg / "zz_lane.py").write_text("X = 1\n", encoding="utf-8")
    monkeypatch.setattr(mtg_utils, "__path__", [*mtg_utils.__path__, str(pkg)])
    monkeypatch.setattr(signals_index, "_ROOT_MODULES", ("mtg_utils.zz_root",))
    tmpdir = tmp_path / "tmpdir"
    tmpdir.mkdir()
    monkeypatch.setenv("TMPDIR", str(tmpdir))
    importlib.invalidate_caches()

    def new_process() -> None:
        monkeypatch.setattr(_import_closure, "_IMPORTS_BY_DIGEST", {})
        monkeypatch.setattr(_import_closure, "_IMPORTS_LOADED", [False])

    new_process()
    return pkg, new_process


class TestImportMemo:
    """The closure walk's per-file import read is memoized by the file's content
    digest, in-process and on disk: a warm walk parses nothing, and a walk after
    an edit is exactly what a fresh parse gives."""

    def test_a_warm_walk_parses_nothing(self, fake_closure, monkeypatch):
        _pkg, new_process = fake_closure
        cold = signals_index.signal_source_files()
        assert {p.name for p in cold} == {"zz_root.py", "zz_lane.py"}

        new_process()

        def boom(*_args):
            raise AssertionError("re-parsed a file whose bytes the memo holds")

        monkeypatch.setattr(_import_closure, "_parse_mtg_imports", boom)
        assert signals_index.signal_source_files() == cold

    def test_an_edit_adding_an_import_reaches_the_new_module(self, fake_closure):
        pkg, new_process = fake_closure
        signals_index.signal_source_files()
        new_process()

        (pkg / "zz_new.py").write_text("Y = 1\n", encoding="utf-8")
        (pkg / "zz_lane.py").write_text(
            "X = 1\n\ndef f():\n    import mtg_utils.zz_new\n", encoding="utf-8"
        )
        importlib.invalidate_caches()
        names = {p.name for p in signals_index.signal_source_files()}
        assert names == {"zz_root.py", "zz_lane.py", "zz_new.py"}

    def test_an_edited_lane_file_invalidates_the_sidecar(
        self, fake_closure, tmp_path, monkeypatch
    ):
        """The sidecar's key still hashes every closure file's bytes: an edit
        that keeps the file's size and mtime still forces a rebuild, in a process
        whose import memo is warm."""
        pkg, new_process = fake_closure
        bulk = tmp_path / "AllPrintings.json"
        bulk.write_text("{}", encoding="utf-8")
        calls = []

        def fake_extract(rec, *_args, **kwargs):
            if kwargs.get("include_membership", True):
                calls.append(rec["oracle_id"])
            return []

        _fake_extractor(monkeypatch, fake_extract)
        records = [{"oracle_id": "oid-1", "name": "Card"}]
        signals_index.load_signals_index(bulk, records=records)
        new_process()
        signals_index.load_signals_index(bulk, records=records)
        assert calls == ["oid-1"]  # warm memo, unchanged source: served

        lane = pkg / "zz_lane.py"
        before = lane.stat()
        lane.write_text("X = 2\n", encoding="utf-8")
        os.utime(lane, ns=(before.st_atime_ns, before.st_mtime_ns))
        assert (lane.stat().st_size, lane.stat().st_mtime_ns) == (
            before.st_size,
            before.st_mtime_ns,
        )
        new_process()
        signals_index.load_signals_index(bulk, records=records)
        assert calls == ["oid-1", "oid-1"]  # rebuilt, never served stale


class TestContentHash:
    def test_changes_when_a_source_file_gains_a_byte(self, tmp_path, monkeypatch):
        fake = tmp_path / "fake_lane.py"
        fake.write_text("x = 1\n", encoding="utf-8")
        monkeypatch.setattr(signals_index, "signal_source_files", lambda: (fake,))

        before = signals_index._content_hash()
        fake.write_text("x = 1  # a comment\n", encoding="utf-8")
        after = signals_index._content_hash()

        assert before != after

    def test_stable_when_nothing_changes(self, tmp_path, monkeypatch):
        fake = tmp_path / "fake_lane.py"
        fake.write_text("x = 1\n", encoding="utf-8")
        monkeypatch.setattr(signals_index, "signal_source_files", lambda: (fake,))

        assert signals_index._content_hash() == signals_index._content_hash()

    def test_changes_with_phase_tag(self, tmp_path, monkeypatch):
        fake = tmp_path / "fake_lane.py"
        fake.write_text("x = 1\n", encoding="utf-8")
        monkeypatch.setattr(signals_index, "signal_source_files", lambda: (fake,))
        monkeypatch.setattr("mtg_utils._phase.PHASE_TAG", "v0.23.0")
        before = signals_index._content_hash()
        monkeypatch.setattr("mtg_utils._phase.PHASE_TAG", "v9.9.9")
        after = signals_index._content_hash()
        assert before != after

    def test_changes_with_sidecar_version(self, tmp_path, monkeypatch):
        fake = tmp_path / "fake_lane.py"
        fake.write_text("x = 1\n", encoding="utf-8")
        monkeypatch.setattr(signals_index, "signal_source_files", lambda: (fake,))
        before = signals_index._content_hash()
        monkeypatch.setattr(signals_index, "SIGNALS_SIDECAR_VERSION", 999)
        after = signals_index._content_hash()
        assert before != after


class TestSignalsIndexSwitch:
    def test_none_reads_builds_and_writes_nothing(self, tmp_path, monkeypatch):
        bulk = tmp_path / "AllPrintings.json"
        bulk.write_text("{}", encoding="utf-8")
        before = sorted(p.name for p in tmp_path.iterdir())
        monkeypatch.setenv("MTG_SKILLS_SIGNALS_INDEX", "none")
        records = [{"oracle_id": "oid-1", "name": "Card"}]
        assert signals_index.load_signals_sidecar(bulk, records=records) is None
        assert signals_index.load_signals_index(bulk, records=records) is None
        assert sorted(p.name for p in tmp_path.iterdir()) == before

    def test_unset_still_builds_and_writes(self, tmp_path, monkeypatch):
        bulk = tmp_path / "AllPrintings.json"
        bulk.write_text("{}", encoding="utf-8")
        monkeypatch.delenv("MTG_SKILLS_SIGNALS_INDEX", raising=False)
        _fake_extractor(monkeypatch, lambda _rec, *_a, **_k: [_sig("ramp")])
        records = [{"oracle_id": "oid-1", "name": "Card"}]
        index = signals_index.load_signals_index(bulk, records=records)
        assert index == {"oid-1": ("ramp|you|",)}
        assert bulk.with_name(bulk.name + ".signals.pkl").exists()


class TestLoadSignalsIndex:
    def test_none_bulk_path_returns_none(self):
        assert signals_index.load_signals_index(None) is None

    def test_missing_file_returns_none(self, tmp_path):
        assert signals_index.load_signals_index(tmp_path / "AllPrintings.json") is None

    def test_builds_persists_and_reuses_cache(self, tmp_path, monkeypatch):
        bulk = tmp_path / "AllPrintings.json"
        bulk.write_text("{}", encoding="utf-8")
        sidecar = bulk.with_name(bulk.name + ".signals.pkl")
        assert not sidecar.exists()

        _fake_extractor(
            monkeypatch,
            lambda _rec, *_args, **_kwargs: [_sig("ramp")],
        )
        records = [{"oracle_id": "oid-1", "name": "Card"}]
        index = signals_index.load_signals_index(bulk, records=records)
        assert index == {"oid-1": ("ramp|you|",)}
        assert sidecar.exists()

        # Second call must be a pure cache hit — a live extractor call here
        # would be a bug, so make one raise.
        def boom(_rec, *_args, **_kwargs):
            raise AssertionError("recomputed despite a fresh, matching sidecar")

        _fake_extractor(monkeypatch, boom)
        cached = signals_index.load_signals_index(bulk, records=records)
        assert cached == index

    def test_bulk_identity_change_invalidates(self, tmp_path, monkeypatch):
        bulk = tmp_path / "AllPrintings.json"
        bulk.write_text("{}", encoding="utf-8")
        calls = []

        def fake_extract(rec, *_args, **kwargs):
            # The index's own pass, not the blink arm's no-membership read.
            if kwargs.get("include_membership", True):
                calls.append(rec["oracle_id"])
            return []

        _fake_extractor(monkeypatch, fake_extract)
        records = [{"oracle_id": "oid-1", "name": "Card"}]
        signals_index.load_signals_index(bulk, records=records)
        assert calls == ["oid-1"]

        # A download-mtgjson refresh: different size (and, typically, mtime).
        bulk.write_text("{}\n\n", encoding="utf-8")
        signals_index.load_signals_index(bulk, records=records)
        assert calls == ["oid-1", "oid-1"]  # rebuilt, never served stale

    def test_content_hash_change_invalidates(self, tmp_path, monkeypatch):
        bulk = tmp_path / "AllPrintings.json"
        bulk.write_text("{}", encoding="utf-8")
        calls = []

        def fake_extract(rec, *_args, **kwargs):
            # The index's own pass, not the blink arm's no-membership read.
            if kwargs.get("include_membership", True):
                calls.append(rec["oracle_id"])
            return []

        _fake_extractor(monkeypatch, fake_extract)
        records = [{"oracle_id": "oid-1", "name": "Card"}]
        signals_index.load_signals_index(bulk, records=records)
        assert calls == ["oid-1"]

        # Simulate a lane-source edit: the content hash changes even though
        # the bulk file itself is untouched.
        monkeypatch.setattr(signals_index, "_content_hash", lambda: "different-hash")
        signals_index.load_signals_index(bulk, records=records)
        assert calls == ["oid-1", "oid-1"]

    def test_sidecar_payload_shape(self, tmp_path, monkeypatch):
        bulk = tmp_path / "AllPrintings.json"
        bulk.write_text("{}", encoding="utf-8")
        _fake_extractor(
            monkeypatch,
            lambda _rec, *_args, **_kwargs: [_sig("ramp")],
        )
        signals_index.load_signals_index(bulk, records=[{"oracle_id": "oid-1"}])
        sidecar = bulk.with_name(bulk.name + ".signals.pkl")
        with sidecar.open("rb") as f:
            payload = pickle.load(f)
        assert payload["version"] == signals_index.SIGNALS_SIDECAR_VERSION
        assert "content_hash" in payload
        assert payload["bulk_identity"][0] == str(bulk)
        assert payload["index"] == {"oid-1": ("ramp|you|",)}
        assert payload["no_membership"] == {"oid-1": ("ramp|you|",)}
        # The concept arms, per oracle_id: the fake "ramp" key is the ramp arm's
        # whole answer for a nonland.
        assert payload["concepts"] == {"oid-1": ("ramp",)}

    def test_round_trips_both_ident_sets(self, tmp_path, monkeypatch):
        """The sidecar stores the idents with the membership floor and without
        it, each as the live extractor answers at that configuration, and serves
        both back from disk; where the floor added nothing the two are one
        object."""
        bulk = tmp_path / "AllPrintings.json"
        bulk.write_text("{}", encoding="utf-8")

        def fake_extract(rec, *_args, include_membership=True, **_kwargs):
            sigs = [_sig("ramp")]
            if include_membership and rec["oracle_id"] == "oid-member":
                sigs.append(_sig("artifacts_matter"))  # what the floor adds
            return sigs

        _fake_extractor(monkeypatch, fake_extract)
        records = [{"oracle_id": "oid-member"}, {"oracle_id": "oid-plain"}]
        built = signals_index.load_signals_sidecar(bulk, records=records)
        assert built is not None

        def boom(_rec, *_args, **_kwargs):
            raise AssertionError("recomputed despite a fresh, matching sidecar")

        _fake_extractor(monkeypatch, boom)
        served = signals_index.load_signals_sidecar(bulk, records=records)
        assert served is not None
        assert served.index == {
            "oid-member": ("artifacts_matter|you|", "ramp|you|"),
            "oid-plain": ("ramp|you|",),
        }
        assert served.no_membership == {
            "oid-member": ("ramp|you|",),
            "oid-plain": ("ramp|you|",),
        }
        assert served.no_membership["oid-plain"] is served.index["oid-plain"]
        assert served == built

    def test_a_payload_without_no_membership_is_rebuilt(self, tmp_path, monkeypatch):
        """A payload of today's version and key lacking the floor-free map is
        never served as the new shape."""
        bulk = tmp_path / "AllPrintings.json"
        bulk.write_text("{}", encoding="utf-8")
        _fake_extractor(monkeypatch, lambda _rec, *_args, **_kwargs: [_sig("ramp")])
        sidecar = bulk.with_name(bulk.name + ".signals.pkl")
        old = {
            "version": signals_index.SIGNALS_SIDECAR_VERSION,
            "content_hash": signals_index._content_hash(),
            "bulk_identity": signals_index.bulk_identity(bulk),
            "index": {"oid-1": ("stale|you|",)},
            "concepts": {"oid-1": ()},
        }
        sidecar.write_bytes(pickle.dumps(old))
        served = signals_index.load_signals_sidecar(
            bulk, records=[{"oracle_id": "oid-1"}]
        )
        assert served is not None
        assert served.index == {"oid-1": ("ramp|you|",)}
        assert served.no_membership == {"oid-1": ("ramp|you|",)}

    def test_a_sidecar_the_previous_version_wrote_is_not_read(
        self, tmp_path, monkeypatch
    ):
        """A sidecar the code before the floor-free map wrote, whole and
        consistent under its own version (its key computed at that version), is
        rebuilt."""
        bulk = tmp_path / "AllPrintings.json"
        bulk.write_text("{}", encoding="utf-8")
        _fake_extractor(monkeypatch, lambda _rec, *_args, **_kwargs: [_sig("ramp")])
        previous = signals_index.SIGNALS_SIDECAR_VERSION - 1
        with monkeypatch.context() as m:
            m.setattr(signals_index, "SIGNALS_SIDECAR_VERSION", previous)
            old_hash = signals_index._content_hash()
        assert old_hash != signals_index._content_hash()
        sidecar = bulk.with_name(bulk.name + ".signals.pkl")
        old = {
            "version": previous,
            "content_hash": old_hash,
            "bulk_identity": signals_index.bulk_identity(bulk),
            "index": {"oid-1": ("stale|you|",)},
            "concepts": {"oid-1": ()},
            "no_membership": {"oid-1": ("stale|you|",)},
        }
        sidecar.write_bytes(pickle.dumps(old))
        served = signals_index.load_signals_sidecar(
            bulk, records=[{"oracle_id": "oid-1"}]
        )
        assert served is not None
        assert served.index == {"oid-1": ("ramp|you|",)}
        assert served.no_membership == {"oid-1": ("ramp|you|",)}

    def test_a_version_2_payload_under_todays_key_is_not_read(
        self, tmp_path, monkeypatch
    ):
        """Version 2 is the shape before the floor-free map. A payload stamped 2
        is refused by the version check alone, even under today's code key and
        in today's full shape (both maps): the version must have moved off 2
        (``VERSION - 1`` above cannot show that, since it moves with it)."""
        bulk = tmp_path / "AllPrintings.json"
        bulk.write_text("{}", encoding="utf-8")
        _fake_extractor(monkeypatch, lambda _rec, *_args, **_kwargs: [_sig("ramp")])
        sidecar = bulk.with_name(bulk.name + ".signals.pkl")
        old = {
            "version": 2,
            "content_hash": signals_index._content_hash(),
            "bulk_identity": signals_index.bulk_identity(bulk),
            "index": {"oid-1": ("stale|you|",)},
            "concepts": {"oid-1": ()},
            "no_membership": {"oid-1": ("stale|you|",)},
        }
        sidecar.write_bytes(pickle.dumps(old))
        served = signals_index.load_signals_sidecar(
            bulk, records=[{"oracle_id": "oid-1"}]
        )
        assert served is not None
        assert served.index == {"oid-1": ("ramp|you|",)}
        assert served.no_membership == {"oid-1": ("ramp|you|",)}

    def test_a_payload_without_concepts_is_rebuilt(self, tmp_path, monkeypatch):
        bulk = tmp_path / "AllPrintings.json"
        bulk.write_text("{}", encoding="utf-8")
        _fake_extractor(
            monkeypatch,
            lambda _rec, *_args, **_kwargs: [_sig("ramp")],
        )
        sidecar = bulk.with_name(bulk.name + ".signals.pkl")
        old = {
            "version": signals_index.SIGNALS_SIDECAR_VERSION,
            "content_hash": signals_index._content_hash(),
            "bulk_identity": signals_index.bulk_identity(bulk),
            "index": {"oid-1": ("stale|you|",)},
        }
        sidecar.write_bytes(pickle.dumps(old))
        index = signals_index.load_signals_index(bulk, records=[{"oracle_id": "oid-1"}])
        assert index == {"oid-1": ("ramp|you|",)}

    def test_loads_records_lazily_when_not_supplied(self, tmp_path, monkeypatch):
        # A non-"AllPrintings.json" name loads as a plain legacy Scryfall bulk
        # list (bulk_loader._read_source's non-MTGJSON branch).
        bulk = tmp_path / "bulk.json"
        bulk.write_text('[{"oracle_id": "oid-1", "name": "Card"}]', encoding="utf-8")
        _fake_extractor(
            monkeypatch,
            lambda _rec, *_args, **_kwargs: [_sig("ramp")],
        )
        index = signals_index.load_signals_index(bulk)
        assert index == {"oid-1": ("ramp|you|",)}


class TestRebuildLock:
    """A stale index is rebuilt by ONE caller at a time; a caller that waited
    reads the sidecar the builder wrote instead of building again."""

    def test_concurrent_loads_build_once(self, tmp_path, monkeypatch):
        bulk = tmp_path / "AllPrintings.json"
        bulk.write_text("{}", encoding="utf-8")
        calls: list[str] = []

        def slow_extract(rec, *_args, **kwargs):
            if kwargs.get("include_membership", True):  # the index's own pass
                calls.append(rec["oracle_id"])
                time.sleep(0.2)
            return [_sig("ramp")]

        _fake_extractor(monkeypatch, slow_extract)
        records = [{"oracle_id": "oid-1", "name": "Card"}]
        results: list[object] = []
        threads = [
            threading.Thread(
                target=lambda: results.append(
                    signals_index.load_signals_index(bulk, records=records)
                )
            )
            for _ in range(3)
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert calls == ["oid-1"]
        assert results == [{"oid-1": ("ramp|you|",)}] * 3

    def test_a_waiter_is_told_why_it_paused(self, tmp_path):
        lock = tmp_path / "x.lock"
        waited = threading.Event()
        entered = threading.Event()

        def second() -> None:
            with exclusive_lock(lock, on_wait=waited.set):
                entered.set()

        with exclusive_lock(lock):
            t = threading.Thread(target=second)
            t.start()
            assert waited.wait(5)
            assert not entered.is_set()  # still blocked while the lock is held
        t.join(5)
        assert entered.is_set()


@pytest.fixture(scope="module")
def snapshot_sidecar(tmp_path_factory):
    """Every snapshot card's record (its real trees seeded first), and a sidecar
    built over them beside a stand-in bulk file — built once for the class
    below."""
    from mtg_utils import testkit

    names = sorted(testkit._snapshot()["cards"])
    assert names, "the committed card snapshot must not be empty"
    records = []
    for name in names:
        testkit.test_signals(name)  # seeds the crosswalk trees memo
        records.append(testkit.test_card(name))
    bulk = tmp_path_factory.mktemp("snapshot-sidecar") / "AllPrintings.json"
    bulk.write_text("{}", encoding="utf-8")
    # Module-scoped, so it cannot take the function-scoped ``monkeypatch``: the
    # suite's "off" (``tests/conftest.py``) is lifted by hand for the build.
    switch = os.environ.pop("MTG_SKILLS_SIGNALS_INDEX", None)
    try:
        assert signals_index.load_signals_index(bulk, records=records) is not None
    finally:
        if switch is not None:
            os.environ["MTG_SKILLS_SIGNALS_INDEX"] = switch
    return names, records, bulk


class TestByteEquivalenceAgainstRealSnapshot:
    """The correctness bar (task #90): the sidecar is a pure cache — every
    stored entry must equal a fresh live ``extract_signals`` run on
    the SAME real card, and every stored concept arm the live predicate, over
    the committed snapshot fixture (no bulk/phase/network needed in CI)."""

    def test_matches_live_extraction_for_every_snapshot_card(self, snapshot_sidecar):
        from mtg_utils import testkit

        names, records, bulk = snapshot_sidecar
        index = signals_index.load_signals_index(bulk, records=records)
        assert index is not None

        seen_oids: set[str] = set()
        checked = 0
        for name, rec in zip(names, records, strict=True):
            oid = rec.get("oracle_id")
            if not oid or oid in seen_oids:
                continue
            seen_oids.add(oid)
            live = {
                f"{s.key}|{s.scope}|{s.subject}" for s in testkit.test_signals(name)
            }
            assert set(index.get(oid, ())) == live, name
            checked += 1
        assert checked > 0

    def test_the_floor_free_idents_match_live_extraction(self, snapshot_sidecar):
        """Every stored floor-free ident set equals a live
        ``extract_signals(..., include_membership=False)`` on the same real card,
        and the one-pass pair equals both live configurations; on some snapshot
        card the floor adds idents, so the two sets are not the same map."""
        from mtg_utils._analysis.signals import extract_signal_pair, extract_signals

        def idents(sigs):
            return [f"{s.key}|{s.scope}|{s.subject}" for s in sigs]

        names, records, bulk = snapshot_sidecar
        served = signals_index.load_signals_sidecar(bulk, records=records)
        assert served is not None
        seen_oids: set[str] = set()
        differ = 0
        for name, rec in zip(names, records, strict=True):
            oid = rec.get("oracle_id")
            if not oid or oid in seen_oids:
                continue
            seen_oids.add(oid)
            live_bare = idents(extract_signals(rec, include_membership=False))
            assert served.no_membership[oid] == tuple(sorted(live_bare)), name
            pair = extract_signal_pair(rec)
            assert idents(pair.with_membership) == idents(extract_signals(rec)), name
            assert idents(pair.without_membership) == live_bare, name
            differ += served.no_membership[oid] != served.index[oid]
        assert differ > 0

    def test_served_concept_arms_match_the_live_predicates(self, snapshot_sidecar):
        """Every registry concept arm, served from the sidecar and seeded the way
        production seeds it, answers exactly what the live predicate does — on
        every snapshot card."""
        names, records, bulk = snapshot_sidecar
        assert theme_presets.seed_signal_key_index(bulk) is True

        concept_presets = [p for p in theme_presets.PRESETS.values() if p.concept]
        assert concept_presets
        held: dict[str, int] = {}
        for name, rec in zip(names, records, strict=True):
            oid = rec.get("oracle_id")
            if not oid:
                continue
            assert oid in theme_presets._CONCEPT_INDEX, name
            for preset in concept_presets:
                live = bool(preset.concept and preset.concept(rec))
                served = theme_presets._concept_holds(preset, rec)
                assert served == live, (preset.name, name)
                held[preset.name] = held.get(preset.name, 0) + live
        # Not vacuous: every arm holds for some snapshot card (its should_match).
        assert all(held.get(p.name) for p in concept_presets), held


def test_build_reports_progress_every_batch_and_at_the_end(monkeypatch):
    """The meter's seam: ``(done, total)`` once at the start (so a reporter's clock
    starts with the pass), every PROGRESS_EVERY records, and once at the end with
    the final call at (total, total)."""
    monkeypatch.setattr(signals_index, "PROGRESS_EVERY", 2)
    records = [{"oracle_id": f"oid-{i}", "name": f"Card {i}"} for i in range(5)]
    _fake_extractor(monkeypatch, lambda _rec, **_kw: [])
    seen: list[tuple[int, int]] = []
    signals_index.build_signals_index(
        records, progress=lambda d, t: seen.append((d, t))
    )
    assert seen == [(0, 5), (2, 5), (4, 5), (5, 5)]


def test_the_installed_hook_is_the_default_reporter(monkeypatch, tmp_path):
    """``load_signals_index`` with no explicit progress uses the process hook the
    hub installs (else the stderr default)."""
    seen: list[tuple[int, int]] = []
    signals_index.set_progress_hook(lambda d, t: seen.append((d, t)))
    try:
        bulk = tmp_path / "bulk.json"
        bulk.write_text("[]", encoding="utf-8")
        monkeypatch.setattr(signals_index, "_read_sidecar", lambda *_a, **_k: None)
        monkeypatch.setattr(signals_index, "_write_sidecar", lambda *_a, **_k: None)
        signals_index.load_signals_index(bulk, [{"oracle_id": "x"}])
    finally:
        signals_index.set_progress_hook(None)
    assert seen == [(0, 1), (1, 1)]
