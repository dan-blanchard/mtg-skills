"""The trees store (``_card_ir.tree_store``): a process persists the corrected trees
it builds, per oracle_id, and the next one reads them without building them —
real cards' phase records (ADR-0056), served through a stand-in records index."""

import json
import os
import pickle
import sqlite3

import pytest

from mtg_utils import _phase
from mtg_utils._analysis.signals import extract_signals
from mtg_utils._card_ir import tree_store, trees
from mtg_utils._card_ir.crosswalk.core import GRANTED_RECOVERY_ATTR
from mtg_utils._card_ir.crosswalk.reads import MEMO_ATTR_PREFIX
from mtg_utils.testkit import test_card, test_phase_records, test_signals


@pytest.fixture
def store(monkeypatch, tmp_path):
    """The store on, beside a stand-in card-data whose records index holds Sol
    Ring's real phase record and Failure // Comply's without the Comply half (phase
    has a record of each such half since v0.155.0). ``new_process()`` writes
    what the process built and forgets the trees' memos, as a process exit does:
    fresh ones of the test's own, so the suite's seeded trees outlive it."""
    cards = {name: test_card(name) for name in ("Sol Ring", "Failure // Comply")}
    blobs = {
        card["oracle_id"]: json.dumps(
            [r for r in test_phase_records(name) if r["name"] != "Comply"]
        ).encode()
        for name, card in cards.items()
    }
    card_data = tmp_path / "card-data.json"
    card_data.write_text("[]")
    known_tokens = tmp_path / "known-tokens.toml"
    known_tokens.write_text("")
    path = tmp_path / "card-data.json.trees.sqlite"  # beside the card-data
    monkeypatch.delenv("MTG_SKILLS_TREE_STORE")
    monkeypatch.setattr(_phase, "_card_data_path", lambda: card_data)
    monkeypatch.setattr(_phase, "ensure_known_tokens", lambda: known_tokens)
    index = trees.PhaseRecordIndex(blobs)
    monkeypatch.setattr(trees, "_phase_record_index", lambda: index)

    memos = ("_TREES_MEMO", "_RECORDS_MEMO", "_BULK_FACES_MEMO", "_FACE_NAMES")

    def new_process() -> None:
        current = trees._tree_store()
        if current is not None:
            current.flush()
        trees._tree_store.cache_clear()
        for memo in memos:
            monkeypatch.setattr(trees, memo, {})

    new_process()
    yield cards, path, new_process
    trees._tree_store.cache_clear()


def _no_build(*_a, **_k):
    raise AssertionError("read from the store, never built")


# invariant: its helper or its table changed with phase v0.155.0, not what it asks
def test_a_stored_tree_reads_as_the_built_one(store, monkeypatch):
    """Sol Ring's trees, written by one process, are the next one's without a
    build, a records index or the mirror schema."""
    cards, _path, new_process = store
    built = trees.trees_for(cards["Sol Ring"])
    assert built
    new_process()

    monkeypatch.setattr(trees, "build_trees", _no_build)
    monkeypatch.setattr(trees, "_phase_record_index", _no_build)
    served = trees.trees_for(cards["Sol Ring"])
    assert served == built
    assert served is not built
    assert trees.has_phase_records(cards["Sol Ring"]["oracle_id"])


# invariant: its helper or its table changed with phase v0.155.0, not what it asks
def test_a_card_phase_has_no_record_for_is_stored_empty(store, monkeypatch):
    """A card newer than the phase pin has no trees; the next process knows it
    without loading the records index."""
    _cards, _path, new_process = store
    stranger = {"oracle_id": "no-such-oracle-id", "name": "Stranger"}
    assert trees.trees_for(stranger) == ()
    new_process()

    monkeypatch.setattr(trees, "_phase_record_index", _no_build)
    assert trees.trees_for(stranger) == ()
    assert not trees.has_phase_records("no-such-oracle-id")


# invariant: asked as phase v0.155.0 says it, and the base has that pin
def test_an_aftermath_card_builds_its_bulk_faces(store, monkeypatch):
    """Comply has no record here, so Failure // Comply read with its bulk faces
    holds a text-only Comply tree that its plain read lacks. The store holds the
    plain read only: the next process's bulk read builds (its own memo,
    ``trees._BULK_TREES_MEMO``), as it would with no store."""
    cards, _path, new_process = store
    failure = cards["Failure // Comply"]
    plain = trees.trees_for(failure)
    new_process()

    with_faces = trees.trees_for(failure, bulk=failure)
    assert "Comply" in {t.name for t in with_faces}
    assert "Comply" not in {t.name for t in plain}
    assert trees.reads_bulk_faces(failure)
    new_process()

    monkeypatch.setattr(trees, "build_trees", _no_build)
    assert trees.trees_for(failure) == plain


# invariant: its helper or its table changed with phase v0.155.0, not what it asks
def test_another_card_data_reads_nothing(store):
    """The card-data file is part of the key: a rewritten one builds again."""
    cards, _path, new_process = store
    trees.trees_for(cards["Sol Ring"])
    new_process()

    card_data = _phase._card_data_path()
    stat = card_data.stat()
    os.utime(card_data, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000))
    assert trees._tree_store().get(cards["Sol Ring"]["oracle_id"]) is None


# invariant: its helper or its table changed with phase v0.155.0, not what it asks
def test_only_the_newest_keys_are_kept(store, monkeypatch):
    """Rows of a key older than the newest KEEP_KEYS are dropped at a write."""
    cards, path, new_process = store
    monkeypatch.setattr(tree_store, "KEEP_KEYS", 1)
    trees.trees_for(cards["Sol Ring"])
    new_process()
    card_data = _phase._card_data_path()
    card_data.write_text("[ ]")  # another key
    trees.trees_for(cards["Sol Ring"])
    new_process()

    with sqlite3.connect(path) as con:
        keys = con.execute("SELECT DISTINCT key FROM trees").fetchall()
    assert len(keys) == 1


# invariant: its helper or its table changed with phase v0.155.0, not what it asks
def test_a_tag_with_no_known_tokens_file_stores_by_the_fallback(store, monkeypatch):
    """Phase ships no known-tokens.toml at the pinned tag: the trees are built
    from the committed fallback, and the store is on, keyed by its bytes."""
    cards, _path, new_process = store
    monkeypatch.setattr(_phase, "ensure_known_tokens", lambda: None)
    new_process()
    assert trees._tree_store() is not None
    built = trees.trees_for(cards["Sol Ring"])
    assert built
    new_process()

    monkeypatch.setattr(trees, "build_trees", _no_build)
    monkeypatch.setattr(trees, "_phase_record_index", _no_build)
    served = trees.trees_for(cards["Sol Ring"])
    assert served == built
    assert served is not built


# invariant: its helper or its table changed with phase v0.155.0, not what it asks
def test_editing_the_fallback_changes_the_key(store, monkeypatch, tmp_path):
    """The fallback's bytes are the identity of what the trees were built from
    where the tag ships no file: an edit builds again."""
    cards, _path, new_process = store
    fallback = tmp_path / "fallback.toml"
    fallback.write_text("[[token]]\nid = 'a'\n")
    monkeypatch.setattr(_phase, "ensure_known_tokens", lambda: None)
    monkeypatch.setattr(trees, "_known_tokens_fallback_path", lambda: fallback)
    new_process()
    trees.trees_for(cards["Sol Ring"])
    new_process()
    assert trees._tree_store().get(cards["Sol Ring"]["oracle_id"]) is not None
    new_process()

    fallback.write_text("[[token]]\nid = 'b'\n")
    assert trees._tree_store().get(cards["Sol Ring"]["oracle_id"]) is None


# invariant: its helper or its table changed with phase v0.155.0, not what it asks
def test_a_per_tag_file_keeps_the_key_it_had(store):
    """With a per-tag file the key is the stat form it always was, and the
    fallback does not enter it."""
    _cards, _path, _new_process = store
    card_data = _phase._card_data_path()
    schema = card_data  # any readable file: only the equality is asked
    tokens = _phase.ensure_known_tokens()
    one = tree_store.store_key(card_data, schema, tokens, card_data)
    other = tree_store.store_key(card_data, schema, tokens, tokens)
    assert one == other
    assert one != tree_store.store_key(card_data, schema, None, card_data)


def test_the_store_key_reads_the_card_ir_alone():
    """The key hashes the trees' import closure: it must not reach the signal
    path (``deck`` once took it there, ``type_line`` is its own module), or every
    lane edit would throw the whole store away."""
    from mtg_utils._import_closure import source_files

    names = {p.as_posix() for p in source_files("mtg_utils._card_ir.trees")}
    assert names
    assert not [n for n in names if "/_analysis/" in n or n.endswith("/deck.py")]


# invariant: its helper or its table changed with phase v0.155.0, not what it asks
def test_an_unreadable_store_degrades_to_building(store):
    cards, path, _new_process = store
    path.write_bytes(b"not a database")
    assert trees.trees_for(cards["Sol Ring"])


def _attrs(obj: object, prefix: str, seen: set[int]) -> set[str]:
    """The ``prefix`` attribute names on the objects reachable from ``obj``."""
    if id(obj) in seen or isinstance(obj, (str, int, float, bytes, type(None))):
        return set()
    seen.add(id(obj))
    if isinstance(obj, (list, tuple, set, frozenset)):
        return set().union(*(_attrs(o, prefix, seen) for o in obj))
    if isinstance(obj, dict):
        return set().union(*(_attrs(o, prefix, seen) for o in obj.values()))
    own = getattr(obj, "__dict__", None)
    if not isinstance(own, dict):
        return set()
    return {k for k in own if k.startswith(prefix)}.union(
        *(_attrs(v, prefix, seen) for v in own.values())
    )


# invariant: the store's own law; the card that shows it was changed
@pytest.mark.parametrize("name", ["Osseous Sticktwister", "Katilda, Dawnhart Prime"])
def test_a_stored_tree_leaves_the_reads_memos_behind(name, monkeypatch):
    """A read's memo on a node is dropped from the stored copy (Osseous
    Sticktwister's owner index is keyed by the ids of the nodes it indexes, which
    a loaded copy doesn't share), while the recovery stage's granted bodies
    (Katilda's, data outside the memo prefix) are kept: the loaded
    copy reads the same signals."""
    card = test_card(name)
    test_signals(name)
    built = trees.trees_for(card)
    live = sorted(map(repr, extract_signals(card)))
    loaded = pickle.loads(tree_store._dumps(built))
    assert _attrs(built, MEMO_ATTR_PREFIX, set())
    assert not _attrs(loaded, MEMO_ATTR_PREFIX, set())
    granted = _attrs(built, GRANTED_RECOVERY_ATTR, set())
    assert granted == _attrs(loaded, GRANTED_RECOVERY_ATTR, set())
    assert granted or name != "Katilda, Dawnhart Prime"

    monkeypatch.setitem(trees._TREES_MEMO, card["oracle_id"], loaded)
    assert sorted(map(repr, extract_signals(card))) == live


def _keys_past_the_limit(path) -> list[int]:
    """The store's size after each key's write, one key past ``KEEP_KEYS``."""
    sizes = []
    for i in range(tree_store.KEEP_KEYS + 1):
        store = tree_store.TreeStore(path, f"key{i}")
        for n in range(20 if i else 400):  # the first key, dropped last, is the big one
            store.put(f"oid{n}", frozenset(), ("x" * 2000,))
        store.flush()
        con = sqlite3.connect(path)
        con.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchall()
        con.close()
        sizes.append(path.stat().st_size)
    return sizes


# invariant: its helper or its table changed with phase v0.155.0, not what it asks
def test_a_store_that_drops_a_key_gets_smaller(tmp_path):
    sizes = _keys_past_the_limit(tmp_path / "store.sqlite")
    assert sizes[-1] < sizes[-2] / 2


# invariant: an existing store is never rewritten to give it auto_vacuum
def test_a_store_made_without_auto_vacuum_is_left_as_it_was(tmp_path):
    path = tmp_path / "store.sqlite"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE older (x)")
    con.close()
    _keys_past_the_limit(path)
    con = sqlite3.connect(path)
    assert con.execute("PRAGMA auto_vacuum").fetchone() == (0,)
    con.close()
